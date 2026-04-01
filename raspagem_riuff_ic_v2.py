# By Douglas Barbosa from Script DSpace -Scraper-v1.py by Prof Viterbo
# Script to scrape TCC data from the UFF RIUFF repository
# # using BeautifulSoup and requests.
# BSI repository /riuff;/handle/1/13771/recent-submissions
# TGI /riuff;/handle/1/13773/recent-submissions
# TSC /riuff/handle/1/15532/recent-submissions

import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import os

base_url = "https://app.uff.br"
start_url = f"{base_url}/riuff;/handle/1/15532/recent-submissions"

csv_path = "tccs_ic_riuff-completoTSC.csv"
log_path = "falhas_ids.txt"

# Função para buscar HTML
def get_html(url):
    try:
        response = requests.get(url, timeout=20)
        response.raise_for_status()
        return BeautifulSoup(response.content, "html.parser")
    except Exception as e:
        print(f"Erro ao acessar {url}: {e}")
        return None

# Função para extrair links de uma página de submissões
def extrair_links(offset):
    url = f"{start_url}?offset={offset}"
    soup = get_html(url)
    if not soup:
        return []
    links = soup.select(".artifact-title a")
    return [base_url + a['href'] for a in links]

# Função para extrair dados de cada TCC
def extrair_dados_do_tcc(url, tentativa=1):
    try:
        soup = get_html(url)
        if not soup:
            raise Exception("Conteúdo vazio")

        titulo = soup.select_one("span.first-page-header.bold")
        autor = soup.select_one("div#item_author a")
        ano_div = soup.select_one("div#item_author")
        resumo = soup.select_one("div.simple-item-view-description div")
        assuntos = soup.select("div#item_subject a")
        pdf_tag = soup.select_one("div.thumbnail a[href$='.pdf']")

        return {
            "Título": titulo.text.strip() if titulo else "",
            "Autor": autor.text.strip() if autor else "",
            "Ano": ano_div.text.split("Postado em:")[1].strip() if ano_div and "Postado em:" in ano_div.text else "",
            "Resumo": resumo.text.strip() if resumo else "",
            "Abstract": "",
            "Assuntos": "; ".join([a.text.strip() for a in assuntos]) if assuntos else "",
            "PDF": base_url + pdf_tag['href'] if pdf_tag else "",
            "URL": url
        }

    except Exception as e:
        if tentativa == 1:
            print(f"⚠️ Erro: {e} - Nova tentativa em 15s")
            time.sleep(15)
            return extrair_dados_do_tcc(url, tentativa=2)
        else:
            print(f"❌ Falha permanente: {url}")
            with open(log_path, "a", encoding="utf-8") as log:
                log.write(url + "\n") 
            return None

# Inicializa CSV se não existir
if not os.path.exists(csv_path):
    df_init = pd.DataFrame(columns=[
        "Título", "Autor", "Ano", "Resumo", "Abstract", "Assuntos", "PDF", "URL"
    ])
    df_init.to_csv(csv_path, index=False, encoding="utf-8-sig", sep=';')

# Total previsto (você pode ajustar com base em inspeção manual)
TOTAL = 1
por_pagina = 20
# offsets = range(0, TOTAL, por_pagina)
offsets = 20, 140, 200, 240,540

for offset in offsets:
    print(f"\n📄 Processando página com offset={offset}...")
    links = extrair_links(offset)
    # links =  'https://app.uff.br/riuff;/handle/1/37236','https://app.uff.br/riuff;/handle/1/31561','https://app.uff.br/riuff;/handle/1/30927','https://app.uff.br/riuff;/handle/1/30924','https://app.uff.br/riuff;/handle/1/30836','https://app.uff.br/riuff;/handle/1/30639','https://app.uff.br/riuff;/handle/1/5669'
    registros = []

    for link in links:
        print(f"🔍 Acessando TCC: {link}")
        dados = extrair_dados_do_tcc(link)
        if dados:
            registros.append(dados)
        time.sleep(10)  # Espera entre requisições para evitar bloqueios

    if registros:
        df = pd.DataFrame(registros)
        df.to_csv(csv_path, index=False, encoding="utf-8-sig", sep=';', mode='a', header=False)
        print(f"✅ {len(registros)} TCCs salvos.")
    else:
        print("⚠️ Nenhum TCC salvo nessa página.")

    
    time.sleep(30)  # Espera antes de processar a próxima página

print("\n🏁 Concluído! Veja os resultados em:")
print(f"📄 {csv_path}")
print(f"🧾 Falhas registradas em: {log_path}")
