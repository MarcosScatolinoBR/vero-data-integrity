import pandas as pd
import numpy as np
import random
import os
import re
from datetime import datetime, timedelta

class VeroSynthesizer:
    def __init__(self):
        self.output_dir = "massa_dados"
        if not os.path.exists(self.output_dir): os.makedirs(self.output_dir)
            
        # Listas Massivas Geradas
        self.nomes = [
            "Marcos", "Maria", "João", "Ana", "Carlos", "Beatriz", "Felipe", "Julia", "Ricardo", "Fernanda", "Lucas", "Mariana", "Roberto", "Patrícia", "Gabriel", "Letícia", "Bruno", "Camila", "Thiago", "Vanessa", "Rafael", "Aline", "Eduardo", "Sandra", "Diego", "Larissa", "Leonardo", "Mônica", "Sérgio", "Tatiane", "Douglas", "Priscila", "Rodrigo", "Renata", "Gustavo", "Cláudia", "André", "Simone", "Maurício", "Erika", "Alexandre", "Fábio", "Natália", "Marcelo", "Cristiane", "Ronaldo", "Débora", "Adriano", "Elisângela", "Vitor", "Sabrina", "Hugo", "Talita", "Igor", "Bianca", "Otávio", "Giovanna", "Caio", "Samuel", "Rebeca", "Arthur", "Vitória", "Bernardo", "Alice", "Heitor", "Sophia", "Lorenzo", "Manuela", "Enzo", "Valentina", "Pedro", "Isabella", "Cauã", "Heloísa", "Matheus", "Luiza", "Davi", "Lorena", "Murilo", "Lívia", "Isaac", "Giovana", "Erick", "Isadora", "Breno", "Kaique", "Cecília", "Danilo", "Eloá", "Luan", "Mirella", "Yago", "Clarice", "Vinícius", "Antonella", "Joaquim", "Lavínia", "Vicente", "Catarina", "Benjamin", "Rosa", "Samuel", "Emanuelly", "Bento", "Esther", "Augusto", "Brenda", "Yuri", "Suelen", "Tarcísio", "Clara", "Antônio", "Maysa", "Francisco", "Aparecida", "Geraldo", "Tereza", "Sebastião", "Lourdes", "Benedito", "Zilda", "Osvaldo", "Cleide", "Hamilton", "Marlene", "Nelson", "Ivone", "Wellington", "Kelly", "Jefferson", "Gisele", "Emerson", "Daniele", "Cássio", "Elaine", "Rogério", "Viviane", "Fabiano", "Tatiana", "Márcio", "Kátia", "Leandro", "Cíntia", "Raimundo", "Eunice", "Adilson", "Sônia", "Júlio", "Tânia", "Reginaldo", "Solange", "Sidney", "Rosana", "Valter", "Marta", "Ailton", "Sueli", "Mário", "Lúcia", "Clóvis", "Gláucia", "Éder", "Ione", "Denílson", "Janete", "Edílson", "Sílvia", "Gilberto", "Neide", "Wagner", "Célia", "Valmir", "Marli", "Jorge", "Vera", "Paulo", "Edna", "Luís", "Rita", "Antônio", "Dalva", "José", "Inês"
        ]
        
        self.sobrenomes = [
            "Silva", "Santos", "Oliveira", "Souza", "Pereira", "Costa", "Rodrigues", "Almeida", "Nascimento", "Carvalho", "Mendes", "Barbosa", "Freitas", "Cardoso", "Ribeiro", "Martins", "Lima", "Gomes", "Dias", "Rocha", "Melo", "Moreira", "Alves", "Teixeira", "Schultz", "Vieira", "Ferreira", "Machado", "Andrade", "Bento", "Cavalcante", "Duarte", "Escobar", "Figueiredo", "Guimarães", "Henrique", "Inácio", "Junqueira", "Lacerda", "Moraes", "Nogueira", "Ortega", "Pacheco", "Queiroz", "Ramos", "Sampaio", "Tavares", "Uchoa", "Valente", "Xavier", "Aguiar", "Barros", "Correia", "Delgado", "Esteves", "Farias", "Galdino", "Horta", "Ibrahim", "Lopes", "Magalhães", "Neto", "Orestes", "Porto", "Reis", "Soares", "Trindade", "Vargas", "Zanetti", "Motta", "Batista", "Miranda", "Campos", "Santana", "Aragão", "Cunha", "Fogaça", "Guerra", "Lemos", "Marques", "Pinheiro", "Prado", "Resende", "Sales", "Toledo", "Viana", "Borges", "Dantas", "Fontes", "Galvão", "Lira", "Monteiro", "Peixoto", "Saraiva"
        ]

        self.locais = {
            "MG": ["Três Pontas", "Lavras", "Varginha", "Belo Horizonte", "Boa Esperança", "Alfenas", "Pouso Alegre"],
            "SP": ["São Paulo", "Campinas", "Santos", "São Bernardo do Campo", "Ribeirão Preto", "Sorocaba", "Osasco"],
            "RJ": ["Rio de Janeiro", "Niterói", "Duque de Caxias", "Petrópolis", "Campos dos Goytacazes"]
        }

    def gerar_nome_completo(self):
        # Lógica de 1 a 3 sobrenomes
        n_sobrenomes = random.choices([1, 2, 3], weights=[40, 40, 20])[0]
        escolhidos = random.sample(self.sobrenomes, n_sobrenomes)
        return f"{random.choice(self.nomes)} {' '.join(escolhidos)}"

    def gerar_doc(self):
        # Alterna entre CPF e CNPJ
        if random.random() > 0.2:
            return f"{random.randint(100,999)}.{random.randint(100,999)}.{random.randint(100,999)}-{random.randint(10,99)}"
        return f"{random.randint(10,99)}.{random.randint(100,999)}.{random.randint(100,999)}/0001-{random.randint(10,99)}"

    def gerar_massa_base(self, n_linhas):
        data = []
        for i in range(n_linhas):
            est = random.choice(list(self.locais.keys()))
            cid = random.choice(self.locais[est])
            d_nasc = datetime(1960, 1, 1) + timedelta(days=random.randint(0, 20000))
            
            row = {
                "ID": 10000 + i,
                "Nome": self.gerar_nome_completo(),
                "Cpf/Cnpj": self.gerar_doc(),
                "Endereco": f"Rua {random.choice(self.sobrenomes)}, {random.randint(1, 5000)}",
                "Data_Nasc_Fundacao": d_nasc.strftime("%d/%m/%Y"),
                "Cidade": cid,
                "Estado": est,
                "Pais": "Brasil",
                "Telefone": f"({random.randint(11,99)}) 9{random.randint(8000,9999)}-{random.randint(1000,9999)}",
                "Email": f"{random.choice(self.nomes).lower()}{random.randint(1,99)}@veromail.com.br",
                "Quantidade": random.randint(1, 50),
                "Preco": round(random.uniform(10.0, 1200.0), 2),
                "Valor_Total": 0,
                "Status": random.choice(["Ativo", "Inativo", "Pendente", "Bloqueado"])
            }
            row["Valor_Total"] = round(row["Quantidade"] * row["Preco"], 2)
            data.append(row)
        return pd.DataFrame(data)

    def aplicar_caos(self, df):
        df_caos = df.copy()
        indices = random.sample(range(len(df_caos)), int(len(df_caos) * 0.25))
        for idx in indices:
            erro = random.choice(['nulo', 'tipo', 'fuzzy', 'dup'])
            if erro == 'nulo':
                df_caos.at[idx, random.choice(['Cpf/Cnpj', 'Telefone'])] = np.nan
            elif erro == 'tipo':
                df_caos.at[idx, 'Preco'] = "ERRO_VALOR"
            elif erro == 'fuzzy':
                df_caos.at[idx, 'Cidade'] = str(df_caos.at[idx, 'Cidade']).lower().replace('ã', 'a')
            elif erro == 'dup' and idx > 0:
                df_caos.iloc[idx] = df_caos.iloc[idx-1]
        return df_caos

if __name__ == "__main__":
    synth = VeroSynthesizer()
    print("\n" + "="*60 + "\n🚀 VERO SYNTHESIZER v2.1 — O GERADOR REAL\n" + "="*60)
    
    n = int(input("🔢 Registros: "))
    projeto = input("📝 Nome do projeto: ").strip().lower().replace(" ", "_")
    formato = input("💾 Formato (1: Excel / 2: CSV): ")
    
    df_final = synth.aplicar_caos(synth.gerar_massa_base(n))
    ext = ".xlsx" if formato == '1' else ".csv"
    path = os.path.join(synth.output_dir, f"{projeto}{ext}")
    
    if formato == '1': df_final.to_excel(path, index=False)
    else: df_final.to_csv(path, index=False, encoding='utf-8-sig')
    
    print(f"\n✅ Concluído! Arquivo pronto para auditoria em: {path}")
