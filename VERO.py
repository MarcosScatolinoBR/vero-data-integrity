import os
import re
import warnings
from typing import List, Dict, Tuple, Set
import pandas as pd
import numpy as np
import requests
from requests.exceptions import RequestException
from thefuzz import fuzz, process
from tqdm import tqdm

# Estabilização de Ambiente e Silenciamento de Depreciações do Pandas
pd.set_option('future.no_silent_downcasting', True)
warnings.simplefilter(action='ignore', category=FutureWarning)


class VeroDataIntegrity:
    """Engine corporativa para auditoria, higienização e governança de dados.

    Realiza higienização geográfica híbrida via API do IBGE, validação algorítmica
    real de CPFs/CNPJ e engenharia de relatórios com mapeamento de anomalias.
    """

    def __init__(self, threshold: int = 85):
        self.threshold = threshold
        self.identity_keys: List[str] = ['cpf', 'cnpj', 'documento', 'id_', 'nome']
        self.ref_cidades: List[str] = self._carregar_municipios_ibge()

    def _carregar_municipios_ibge(self) -> List[str]:
        """Busca a base oficial de municípios do Brasil via API do IBGE com fallback seguro."""
        print("[SINC] Sincronizando base de dados com o IBGE...")
        try:
            url = "https://servicodados.ibge.gov.br/api/v1/localidades/municipios"
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                municipios = [m['nome'] for m in response.json()]
                print(f"[OK] {len(municipios)} cidades carregadas com sucesso.")
                return municipios
            raise ValueError("Resposta inválida da API do IBGE.")
        except RequestException:
            print("[AVISO] Falha de conexão com a API do IBGE. Ativando backup regional offline.")
            return ["Três Pontas", "Lavras", "Varginha", "Belo Horizonte", "São Paulo", "Rio de Janeiro"]

    def _limpar_string(self, texto: any) -> str:
        """Sanitiza strings removendo espaços extras e caracteres não-alfanuméricos."""
        if pd.isna(texto):
            return ""
        s = str(texto).lower().strip()
        s = re.sub(r'[^\w\s]', '', s)
        return s

    def _validar_cpf_real(self, cpf: str) -> bool:
        """Aplica o algoritmo matemático oficial de validação de dígitos verificadores do CPF."""
        if len(cpf) != 11 or cpf == cpf[0] * 11:
            return False
        
        # Validação do primeiro dígito
        soma_1 = sum(int(cpf[i]) * (10 - i) for i in range(9))
        d1 = ((soma_1 * 10) % 11) % 10
        if int(cpf[9]) != d1:
            return False
            
        # Validação do segundo dígito
        soma_2 = sum(int(cpf[i]) * (11 - i) for i in range(10))
        d2 = ((soma_2 * 10) % 11) % 10
        return int(cpf[10]) == d2

    def _validar_cnpj_real(self, cnpj: str) -> bool:
        """Aplica o algoritmo matemático oficial de validação de dígitos verificadores do CNPJ."""
        if len(cnpj) != 14 or cnpj == cnpj[0] * 14:
            return False
            
        pesos_1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        pesos_2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        
        # Validação do primeiro dígito
        soma_1 = sum(int(cnpj[i]) * pesos_1[i] for i in range(12))
        d1 = 0 if soma_1 % 11 < 2 else 11 - (soma_1 % 11)
        if int(cnpj[12]) != d1:
            return False
            
        # Validação do segundo dígito
        soma_2 = sum(int(cnpj[i]) * pesos_2[i] for i in range(13))
        d2 = 0 if soma_2 % 11 < 2 else 11 - (soma_2 % 11)
        return int(cnpj[13]) == d2

    def validar_cidade(self, valor: any) -> Tuple[str, bool]:
        """Executa validação híbrida geográfica utilizando regras de cognatos e Lógica Fuzzy."""
        original = str(valor).strip()
        if original == "" or original.lower() == "nan":
            return original, True
            
        limpo = self._limpar_string(original)
        
        # Regra prioritária para tratamento customizado de Três Pontas (Cognatos)
        if ('3' in limpo and 'ponta' in limpo) or (limpo == 'trespontas'):
            return "Três Pontas", False
            
        # Busca por similaridade na base consolidada do IBGE
        match, score = process.extractOne(original, self.ref_cidades, scorer=fuzz.token_sort_ratio)
        
        if score >= self.threshold:
            return match, False
        
        if re.search(r'[&#@$*%]', original):
            return original, True
            
        return original, (score < 70)

    def validar_documento(self, doc: any, coluna: str) -> bool:
        """Centraliza o fluxo de validação documental (CPF/CNPJ) com base no nome da coluna."""
        if pd.isna(doc):
            return True
        numeros = re.sub(r'\D', '', str(doc))
        
        if 'cpf' in coluna.lower():
            return not self._validar_cpf_real(numeros)
        if 'cnpj' in coluna.lower():
            return not self._validar_cnpj_real(numeros)
        return False

    def find_duplicates(self, df: pd.DataFrame) -> pd.DataFrame:
        """Localiza duplicidades na base de dados com base nas chaves de identidade configuradas."""
        temp_df = df.copy()
        id_cols = [c for c in df.columns if any(k in c.lower() for k in self.identity_keys)]
        if not id_cols:
            return pd.DataFrame()
            
        for col in id_cols:
            temp_df[col] = temp_df[col].astype(str).str.strip().str.upper()
            
        dup_mask = temp_df.duplicated(subset=id_cols, keep=False)
        return df[dup_mask].sort_values(by=id_cols)

    def run(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        """Executa o pipeline completo de auditoria e higienização de dados."""
        dirty_indices: Set[int] = set()
        anomalies: List[Dict] = []
        df_original = df.copy()
        df_clean = df.copy()

        print("\n[INFO] Auditando integridade da base...")
        for col in tqdm(df.columns, desc="Processando Colunas"):
            # Fluxo 1: Validação Geográfica
            if 'cidade' in col.lower():
                for idx in df.index:
                    novo, erro = self.validar_cidade(df.at[idx, col])
                    df_clean.at[idx, col] = novo
                    if erro:
                        dirty_indices.add(idx)
                        anomalies.append({
                            "Coluna": col, "Linha_Orig": idx + 2, "Erro": "CIDADE_INVALIDA", 
                            "Valor": df.at[idx, col], "df_idx": idx
                        })
            
            # Fluxo 2: Validação Documental Real
            elif any(k in col.lower() for k in ['cpf', 'cnpj']):
                for idx in df.index:
                    if self.validar_documento(df.at[idx, col], col):
                        dirty_indices.add(idx)
                        anomalies.append({
                            "Coluna": col, "Linha_Orig": idx + 2, "Erro": "DOCUMENTO_INVALIDO", 
                            "Valor": df.at[idx, col], "df_idx": idx
                        })

            # Fluxo 3: Validação de Estrutura Telefônica
            elif any(k in col.lower() for k in ['fone', 'tel']):
                for idx in df.index:
                    nums = re.sub(r'\D', '', str(df.at[idx, col]))
                    if len(nums) < 10 or len(nums) > 11:
                        dirty_indices.add(idx)
                        anomalies.append({
                            "Coluna": col, "Linha_Orig": idx + 2, "Erro": "TELEFONE_INVALIDO", 
                            "Valor": df.at[idx, col], "df_idx": idx
                        })

        df_review = df_original.loc[list(dirty_indices)].copy()
        df_clean_final = df_clean.drop(index=list(dirty_indices)).copy()
        df_duplicates = self.find_duplicates(df_clean_final)

        return df_clean_final, df_review, pd.DataFrame(anomalies), df_original, df_duplicates


def ler_csv_com_fallback(caminho_arquivo: str) -> pd.DataFrame:
    """Tenta ler arquivos CSV rotacionando os encodings mais comuns do mercado corporativo."""
    encodings = ['utf-8', 'utf-8-sig', 'latin1', 'cp1252']
    for enc in encodings:
        try:
            return pd.read_csv(caminho_arquivo, encoding=enc)
        except (UnicodeDecodeError, LookupError):
            continue
    raise ValueError("Falha crítica: Não foi possível decodificar o CSV com os encodings padrão.")


if __name__ == "__main__":
    PASTA_IN = "analise"
    if not os.path.exists(PASTA_IN):
        os.makedirs(PASTA_IN)

    print("\n" + "=" * 60 + "\n          VERO DATA INTEGRITY v3.9.5 — ENTERPRISE\n" + "=" * 60)
    
    arquivo_nome = input(f"\n[ENTRADA] Digite o nome do arquivo em '/{PASTA_IN}/': ").strip()
    caminho_final_in = os.path.join(PASTA_IN, arquivo_nome)

    if os.path.exists(caminho_final_in):
        # Determina o motor de leitura correto com base na extensão
        if arquivo_nome.endswith('.xlsx'):
            df_entrada = pd.read_excel(caminho_final_in)
        else:
            df_entrada = ler_csv_com_fallback(caminho_final_in)
            
        projeto_nome = input(f"[ENTRADA] Nome do Projeto: ").strip() or "auditoria"
        
        # Construção da arquitetura de diretórios de saída
        pasta_raiz = projeto_nome
        pasta_relatorios = os.path.join(pasta_raiz, "relatorios")
        pasta_dados_finais = os.path.join(pasta_raiz, "dados_finais")
        os.makedirs(pasta_relatorios, exist_ok=True)
        os.makedirs(pasta_dados_finais, exist_ok=True)

        # Inicialização da Engine
        vero_engine = VeroDataIntegrity()
        clean, review, anomalies, original, duplicates = vero_engine.run(df_entrada)

        print("\n[SAÍDA] Selecione os formatos desejados: [1] Excel [2] CSV")
        formato_escolha = input("Opções (ex: 1,2): ")

        if '1' in formato_escolha:
            output_excel_path = os.path.join(pasta_relatorios, f"Relatorio_{projeto_nome}.xlsx")
            with pd.ExcelWriter(output_excel_path, engine='xlsxwriter', engine_kwargs={'options': {'nan_inf_to_errors': True}}) as writer:
                original.to_excel(writer, sheet_name='Base_Original', index=False)
                clean.to_excel(writer, sheet_name='Base_Limpa', index=False)
                review.to_excel(writer, sheet_name='Itens_Para_Revisao', index=False)
                duplicates.to_excel(writer, sheet_name='Suspeitos_Duplicados', index=False)

                workbook = writer.book
                ws_original = writer.sheets['Base_Original']
                ws_revisao = writer.sheets['Itens_Para_Revisao']
                
                # Formatação Visual Corporativa (UX de Erros)
                fmt_erro_critico = workbook.add_format({'bg_color': '#FFC7CE', 'font_color': '#9C0006', 'border': 1})
                fmt_duplicidade = workbook.add_format({'bg_color': '#FFEB9C', 'font_color': '#9C6500'})

                mapa_indices_revisao = {idx: posicao for posicao, idx in enumerate(review.index)}
                
                if not duplicates.empty:
                    for idx in duplicates.index:
                        ws_original.set_row(idx + 1, None, fmt_duplicidade)
                        
                if not anomalies.empty:
                    for _, erro_linha in anomalies.iterrows():
                        col_idx = original.columns.get_loc(erro_linha['Coluna'])
                        valor_celula = "" if pd.isna(erro_linha['Valor']) else erro_linha['Valor']
                        
                        ws_original.write(erro_linha['Linha_Orig'] - 1, col_idx, valor_celula, fmt_erro_critico)
                        if erro_linha['df_idx'] in mapa_indices_revisao:
                            ws_revisao.write(mapa_indices_revisao[erro_linha['df_idx']] + 1, col_idx, valor_celula, fmt_erro_critico)
                            
            print(f"[OK] Dashboard em Excel gerado com sucesso em: /{pasta_relatorios}")

        if '2' in formato_escolha:
            clean.to_csv(os.path.join(pasta_dados_finais, f"{projeto_nome}_LIMPO.csv"), index=False, encoding='utf-8-sig')
            print(f"[OK] Arquivo higienizado em CSV gerado em: /{pasta_dados_finais}")

        print(f"\n[SUCESSO] Processo de auditoria de dados finalizado!")
    else:
        print("[ERRO CRÍTICO] Arquivo de entrada não foi localizado na pasta indicada.")
