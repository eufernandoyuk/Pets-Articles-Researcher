import os #permite que o código acesse variáveis de ambiente
import requests #permite que o código faça requisições HTTP
import time #permite que o código faça pausas temporárias entre as requisições
import json #permite que o código manipule dados em formato JavaScript Object Notation (JSON)
from google import genai  #permite que o código use a API do Gemini para gerar respostas de IA
from google.genai import types #permite que o código use tipos de dados específicos da API do Gemini
from dotenv import load_dotenv #permite que o código carregue variáveis de ambiente de um arquivo .env

#Carrega as variáveis de ambiente do arquivo .env
from pathlib import Path

# Descobre o caminho exato da pasta onde o script está salvo
caminho_da_pasta = Path(__file__).resolve().parent
caminho_do_env = caminho_da_pasta / ".env"

# Força o carregamento do arquivo usando o caminho completo
load_dotenv(dotenv_path=caminho_do_env)

# Agora o código pode acessar as chaves de forma invisível e segura
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID_RAW = os.environ.get("TELEGRAM_CHAT_ID")

# --- Validação das variáveis de ambiente obrigatórias ---
# Evita que o script quebre mais adiante com um erro confuso caso
# alguma chave esteja faltando no .env
faltando = []
if not GEMINI_API_KEY:
    faltando.append("GEMINI_API_KEY")
if not TELEGRAM_TOKEN:
    faltando.append("TELEGRAM_TOKEN")
if not TELEGRAM_CHAT_ID_RAW:
    faltando.append("TELEGRAM_CHAT_ID")

if faltando:
    raise RuntimeError(
        f"❌ Variáveis de ambiente ausentes no .env: {', '.join(faltando)}"
    )

# Como o chat ID no código precisa ser um número inteiro, convertemos aqui:
TELEGRAM_CHAT_ID = int(TELEGRAM_CHAT_ID_RAW)

# Confirmação (sem expor os valores reais das chaves/IDs em log)
print("--- VERIFICAÇÃO DE VARIÁVEIS DE AMBIENTE ---")
print("Chave Gemini encontrada:", bool(GEMINI_API_KEY))
print("Token Telegram encontrado:", bool(TELEGRAM_TOKEN))
print("Chat ID encontrado:", bool(TELEGRAM_CHAT_ID_RAW))
print("---------------------------------------------")

ARQUIVO_HISTORICO = "artigos_vistos.txt"

# Número máximo de artigos de qualidade que queremos coletar por execução
MAX_ARTIGOS_POR_EXECUCAO = 1

# ==========================================
# 2. FUNÇÕES AUXILIARES
# ==========================================

def carregar_artigos_vistos():
    """Lê o arquivo de histórico e retorna um conjunto (set) de IDs já vistos."""
    if not os.path.exists(ARQUIVO_HISTORICO):
        return set()
    with open(ARQUIVO_HISTORICO, "r", encoding="utf-8") as f:
        return {linha.strip() for linha in f.readlines() if linha.strip()}

def salvar_novo_artigo(id_artigo):
    """Adiciona o ID de um novo artigo ao arquivo de histórico."""
    with open(ARQUIVO_HISTORICO, "a", encoding="utf-8") as f:
        f.write(f"{id_artigo}\n")

# ==========================================
# 3. ETAPAS DO FLUXO PRINCIPAL
# ==========================================

def buscar_artigos_cientificos():
    """Etapa 1: Busca artigos na Crossref filtrando por grandes editoras e revistas veterinárias."""
    print("🤖 Buscando artigos científicos na Nature e Frontiers via Crossref...")

    url = "https://api.crossref.org/works"

    # Termos de busca focados em comportamento de cães e gatos
    query_termos = "(dog OR cat OR canine OR feline) AND (behavior OR welfare OR ethology)"

    params = {
        "query": query_termos,
        # Filtros: Apenas artigos com resumo (abstract) e publicados em revistas científicas
        "filter": "type:journal-article,has-abstract:true",
        "rows": 15, # Buscamos 15 para ter uma margem boa de filtragem
        "sort": "published",
        "order": "desc"
    }

    headers = {
        "User-Agent": "BotPesquisadorPets/1.0 (mailto:seu_email@provedor.com)" # Lembre de ajustar seu e-mail aqui
    }

    try:
        response = requests.get(url, params=params, headers=headers, timeout=15)

        if response.status_code == 200:
            dados = response.json()
            itens = dados.get("message", {}).get("items", [])
            artigos = []

            # Palavras-chave que indicam revistas de alto impacto do seu nicho
            fontes_aceitas = ["frontiers", "nature", "springer", "elsevier", "veterinary", "animal", "wiley", "plos"]

            for item in itens:
                titulos = item.get("title", [])
                titulo = titulos[0] if titulos else "Título indisponível"
                abstract = item.get("abstract", "")
                url_artigo = item.get("URL", "Sem link disponível")
                id_artigo = item.get("DOI", url_artigo)

                # Identifica onde o artigo foi publicado
                container_title = "".join(item.get("container-title", [])).lower()
                publisher = item.get("publisher", "").lower()

                # Checa se o artigo pertence a uma das grandes editoras ou revistas do nicho
                valido = any(termo in container_title or termo in publisher for termo in fontes_aceitas)

                # Se for válido e tiver resumo, nós adicionamos à lista
                if valido and abstract:
                    # Limpeza rápida de tags XML que a Crossref costuma colocar no meio do texto
                    abstract = abstract.replace("<jats:p>", "").replace("</jats:p>", "")
                    abstract = abstract.replace("<jats:title>", "").replace("</jats:title>", "")
                    abstract = abstract.replace("<jats:sec>", "").replace("</jats:sec>", "")

                    artigos.append({
                        "paperId": id_artigo,
                        "title": titulo,
                        "abstract": abstract,
                        "url": url_artigo
                    })

                    # Se já encontramos artigos suficientes de qualidade, podemos parar a busca
                    if len(artigos) >= MAX_ARTIGOS_POR_EXECUCAO:
                        break

            return artigos
        else:
            print(f"❌ Erro na API da Crossref: Status {response.status_code}")
            return []
    except Exception as e:
        print(f"❌ Falha de conexão ao buscar artigos na Crossref: {e}")
        return []

def resumir_com_gemini(titulo, abstract_original):
    """Etapa 2 e 3: Envia o resumo técnico em inglês para o Gemini traduzir e sintetizar."""
    print(f"🧠 Inteligência Artificial analisando o artigo: {titulo[:40]}...")

    client = genai.Client(api_key=GEMINI_API_KEY)

    prompt = f"""
    Você é um cientista sênior especialista em comportamento animal (etologia) e bem-estar de cães e gatos.
    Sua tarefa é ler o título e o resumo técnico (abstract) em inglês de um paper e gerar uma síntese estruturada estritamente em português brasileiro.

    Regras de formatação (Use exatamente estas tags HTML para o Telegram aceitar):
    - Use <b>Texto</b> para negrito.
    - Use <i>Texto</i> para itálico.

    Estrutura desejada do retorno:
    <b>Título Traduzido:</b> [Escreva aqui o título traduzido de forma clara]

    <b>🎯 Objetivo do Estudo:</b>
    [Explicar em uma ou duas frases o que os pesquisadores queriam descobrir]

    <b>🔬 Metodologia:</b>
    [Como o teste foi feito com os animais? Ex: observação de 50 cães em abrigo, questionário com tutores, etc.]

    <b>💡 Principais Descobertas:</b>
    [Quais foram os resultados reais e conclusões do artigo?]

    <b>🐾 Aplicação Prática:</b>
    [Como adestradores, veterinários ou tutores podem usar essa informação no dia a dia?]

    Dados do artigo para análise:
    Título Original: {titulo}
    Abstract: {abstract_original}
    """

    try:
        response = client.models.generate_content(
            model='gemini-2.0-flash',
            contents=prompt,
        )
        return response.text
    except Exception as e:
        print(f"❌ Erro ao chamar a API do Gemini: {e}")
        return None

def enviar_mensagem_telegram(texto_formatado, url_artigo):
    """Etapa 4: Formata a mensagem final e faz o disparo para o seu Telegram."""
    # CORREÇÃO: o domínio correto da API do Telegram é api.telegram.org (não .com)
    url_telegram = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    mensagem_final = f"{texto_formatado}\n\n<b>🔗 Artigo Original:</b> {url_artigo}"

    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": mensagem_final,
        "parse_mode": "HTML"
    }

    try:
        res = requests.post(url_telegram, json=payload, timeout=10)
        if res.status_code == 200:
            print("✅ Notificação enviada com sucesso para o Telegram!")
        else:
            print(f"❌ Falha ao enviar para o Telegram: {res.text}")
    except Exception as e:
        print(f"❌ Erro de conexão com o Telegram: {e}")

def executar_bot():
    artigos_vistos = carregar_artigos_vistos()
    lista_artigos = buscar_artigos_cientificos()

    if not lista_artigos:
        print("📭 Nenhum artigo retornado na busca atual.")
        return

    novos_artigos_processados = 0

    for artigo in lista_artigos:
        id_artigo = artigo.get("paperId")
        titulo = artigo.get("title")
        abstract = artigo.get("abstract")
        url_original = artigo.get("url")

        if id_artigo in artigos_vistos:
            print(f"⏭️ Ignorando artigo já visto anteriormente: {titulo[:40]}...")
            continue

        if not abstract:
            print(f"⚠️ Artigo sem abstract disponível para análise: {titulo[:40]}")
            continue

        resumo_ia = resumir_com_gemini(titulo, abstract)

        if resumo_ia:
            enviar_mensagem_telegram(resumo_ia, url_original)
            salvar_novo_artigo(id_artigo)
            novos_artigos_processados += 1

            time.sleep(5) # Faz o código esperar 5 segundos antes do próximo artigo

    print(f"\n🎉 Varredura concluída! {novos_artigos_processados} novos artigos enviados.")

if __name__ == "__main__":
    executar_bot()