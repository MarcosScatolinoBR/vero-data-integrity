import pandas as pd
import numpy as np
import os
import re
import warnings
import requests
from thefuzz import fuzz, process
from tqdm import tqdm

# Estabilização e Silenciamento de Avisos
pd.set_option('future.no_silent_downcasting', True)
warnings.simplefilter(action='ignore', category=FutureWarning)

class VeroDataIntegrity:
    def __init__(self, threshold=0.8):
        self.threshold = threshold
        self.identity_keys = ['cpf', 'cnpj', 'documento', 'id_', 'nome']
        # Sincronização automática com a base do IBGE (Todas as 5.570 cidades)
        self.ref_cidades = self._carregar_municipios_ibge()

    def _carregar_municipios_ibge(self):
        """Busca a lista oficial de municípios via API do IBGE."""
        print("[SINC] Sincronizando base de dados com o IBGE...")
        try:
            url = "https://servicodados.ibge.gov.br/api/v1/localidades/municipios"
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                municipios = [m['nome'] for m in response.json()]
                print(f"[OK] {len(municipios)} cidades carregadas com sucesso.")
                return municipios
            else: raise Exception()
        except:
            print("[AVISO] Falha ao conectar no IBGE. Usando backup regional.")
            return ["Três Pontas", "Lavras", "Varginha", "Belo Horizonte", "São Paulo", "Rio de Janeiro"]

    def _limpar_string(self, s):
        """Remove lixo ASCII para comparação limpa."""
        if pd.isna(s): return ""
        s = str(s).lower().strip()
        s = re.sub(r'[^\w\s]', '', s)
        return s

    def validar_cidade(self, valor):
        """Validação Híbrida: IBGE + Regras de Cognatos + Filtro ASCII."""
        original = str(valor).strip()
        if original == "" or original.lower() == "nan": return original, True
            
        limpo = self._limpar_string(original)
        
        # 1. Regra prioritária para Três Pontas (Cognatos)
        if ('3' in limpo and 'ponta' in limpo) or (limpo == 'trespontas'):
            return "Três Pontas", False
            
        # 2. Busca no dicionário global do IBGE
        match, score = process.extractOne(original, self.ref_cidades, scorer=fuzz.token_sort_ratio)
        
        if score >= 85: # Correção automática (ex: Tres Pontas -> Três Pontas)
            return match, False
        
        # 3. Se não bate com IBGE, checa se tem caracteres corrompidos (ASCII)
        if re.search(r'[&#@$*%]', original):
            return original, True # Marca erro pelo símbolo estranho
            
        # 4. Se o nome está limpo mas o score é baixo demais, joga para revisão
        return original, (score < 70)

    def validar_documento(self, doc, col):
        """Valida quantidade exata de dígitos de CPF (11) e CNPJ (14)."""
        if pd.isna(doc): return True
        numeros = re.sub(r'\D', '', str(doc))
        if 'cpf' in col.lower(): return len(numeros) != 11
        if 'cnpj' in col.lower(): return len(numeros) != 14
        return False

    def find_duplicates(self, df):
        """Busca duplicidade baseada em chaves de identidade."""
        temp_df = df.copy()
        id_cols = [c for c in df.columns if any(k in c.lower() for k in self.identity_keys)]
        if not id_cols: return pd.DataFrame()
        for col in id_cols:
            temp_df[col] = temp_df[col].astype(str).str.strip().str.upper()
        dup_mask = temp_df.duplicated(subset=id_cols, keep=False)
        return df[dup_mask].sort_values(by=id_cols)

    def run(self, df):
        dirty_indices = set()
        anomalies = []
        df_original = df.copy()
        df_clean = df.copy()

        print("\n[INFO] Auditando integridade da base...")
        for col in tqdm(df.columns, desc="Colunas"):
            # Validação Geográfica (IBGE Shield)
            if 'cidade' in col.lower():
                for idx in df.index:
                    novo, erro = self.validar_cidade(df.at[idx, col])
                    df_clean.at[idx, col] = novo
                    if erro:
                        dirty_indices.add(idx); anomalies.append({"Coluna": col, "Linha_Orig": idx+2, "Erro": "CIDADE/ASCII", "Valor": df.at[idx, col], "df_idx": idx})
            
            # Validação de Documentos (Dígitos)
            elif any(k in col.lower() for k in ['cpf', 'cnpj']):
                for idx in df.index:
                    if self.validar_documento(df.at[idx, col], col):
                        dirty_indices.add(idx); anomalies.append({"Coluna": col, "Linha_Orig": idx+2, "Erro": "DOC_DÍGITOS", "Valor": df.at[idx, col], "df_idx": idx})

            # Validação de Telefones
            elif any(k in col.lower() for k in ['fone', 'tel']):
                for idx in df.index:
                    nums = re.sub(r'\D', '', str(df.at[idx, col]))
                    if len(nums) < 10 or len(nums) > 11:
                        dirty_indices.add(idx); anomalies.append({"Coluna": col, "Linha_Orig": idx+2, "Erro": "FONE_INVÁLIDO", "Valor": df.at[idx, col], "df_idx": idx})

        df_review = df_original.loc[list(dirty_indices)].copy()
        df_clean_final = df_clean.drop(index=list(dirty_indices)).copy()
        df_duplicates = self.find_duplicates(df_clean_final)

        return df_clean_final, df_review, pd.DataFrame(anomalies), df_original, df_duplicates

if __name__ == "__main__":
    PASTA_IN = "analise"
    if not os.path.exists(PASTA_IN): os.makedirs(PASTA_IN)

    print("\n" + "="*60 + "\n          VERO DATA INTEGRITY v3.9.5 — FULL MODE\n" + "="*60)
    
    arquivo = input(f"\n[ENTRADA] Arquivo em '/{PASTA_IN}/': ").strip()
    caminho_in = os.path.join(PASTA_IN, arquivo)

    if os.path.exists(caminho_in):
        df_in = pd.read_excel(caminho_in) if arquivo.endswith('.xlsx') else pd.read_csv(caminho_in)
        projeto = input(f"[ENTRADA] Nome do Projeto: ").strip() or "auditoria"
        
        # Criação de estrutura de pastas
        p_root = projeto
        p_rel = os.path.join(p_root, "relatorios")
        p_fin = os.path.join(p_root, "dados_finais")
        os.makedirs(p_rel, exist_ok=True); os.makedirs(p_fin, exist_ok=True)

        vero = VeroDataIntegrity()
        clean, review, anomalies, original, duplicates = vero.run(df_in)

        print("\n[SAÍDA] Escolha os formatos: [1] Excel [2] CSV")
        escolha = input("Opções (ex: 1,2): ")

        if '1' in escolha:
            output_path = os.path.join(p_rel, f"Relatorio_{projeto}.xlsx")
            with pd.ExcelWriter(output_path, engine='xlsxwriter', engine_kwargs={'options': {'nan_inf_to_errors': True}}) as writer:
                original.to_excel(writer, sheet_name='Base_Original', index=False)
                clean.to_excel(writer, sheet_name='Base_Limpa', index=False)
                review.to_excel(writer, sheet_name='Itens_Para_Revisao', index=False)
                duplicates.to_excel(writer, sheet_name='Suspeitos_Duplicados', index=False)

                wb, ws_orig, ws_rev = writer.book, writer.sheets['Base_Original'], writer.sheets['Itens_Para_Revisao']
                fmt_erro = wb.add_format({'bg_color': '#FFC7CE', 'font_color': '#9C0006', 'border': 1})
                fmt_dup = wb.add_format({'bg_color': '#FFEB9C', 'font_color': '#9C6500'})

                rev_map = {idx: pos for pos, idx in enumerate(review.index)}
                if not duplicates.empty:
                    for idx in duplicates.index: ws_orig.set_row(idx + 1, None, fmt_dup)
                if not anomalies.empty:
                    for _, err in anomalies.iterrows():
                        col_idx = original.columns.get_loc(err['Coluna'])
                        v = "" if pd.isna(err['Valor']) else err['Valor']
                        ws_orig.write(err['Linha_Orig']-1, col_idx, v, fmt_erro)
                        if err['df_idx'] in rev_map:
                            ws_rev.write(rev_map[err['df_idx']] + 1, col_idx, v, fmt_erro)
            print(f"[OK] Excel gerado em /{p_rel}")

        if '2' in escolha:
            clean.to_csv(os.path.join(p_fin, f"{projeto}_LIMPO.csv"), index=False, encoding='utf-8-sig')
            print(f"[OK] CSV gerado em /{p_fin}")

        print(f"\n[SUCESSO] Auditoria completa!")
    else:
        print("[ERRO] Arquivo não encontrado.")
