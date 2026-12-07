import os
import html
import time
import requests
from pathlib import Path
from dotenv import load_dotenv
from deep_translator import GoogleTranslator

# ==========================================
# 1. CONFIGURAÇÃO
# ==========================================

caminho_da_pasta = Path(__file__).resolve().parent
caminho_do_env = caminho_da_pasta / ".env"

# Carrega o .env localmente (no GitHub Actions, ele usará os Secrets automaticamente)
load_dotenv(dotenv_path=caminho_do_env)

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID_RAW = os.environ.get("TELEGRAM_CHAT_ID")

# --- Validação das variáveis de ambiente obrigatórias ---
faltando = []
if not TELEGRAM_TOKEN:
    faltando.append("TELEGRAM_TOKEN")
if not TELEGRAM_CHAT_ID_RAW:
    faltando.append("TELEGRAM_CHAT_ID")

if faltando:
    raise RuntimeError(
        f"❌ Variáveis de ambiente ausentes: {', '.join(faltando)}"
    )

TELEGRAM_CHAT_ID = int(TELEGRAM_CHAT_ID_RAW)

print("--- VERIFICAÇÃO DE VARIÁVEIS DE AMBIENTE ---")
print("Token Telegram encontrado:", bool(TELEGRAM_TOKEN))
print("Chat ID encontrado:", bool(TELEGRAM_CHAT_ID_RAW))
print("---------------------------------------------")

ARQUIVO_HISTORICO = caminho_da_pasta / "artigos_vistos.txt"
MAX_ARTIGOS_POR_EXECUCAO = 10

# ==========================================
# 2. FUNÇÕES AUXILIARES
# ==========================================

def carregar_artigos_vistos():
    """Lê o arquivo de histórico e retorna um conjunto (set) de IDs já vistos."""
    if not ARQUIVO_HISTORICO.exists():
        return set()
    with open(ARQUIVO_HISTORICO, "r", encoding="utf-8") as f:
        return {linha.strip() for linha in f.readlines() if linha.strip()}

def salvar_novo_artigo(id_artigo):
    """Adiciona o ID de um novo artigo ao arquivo de histórico."""
    with open(ARQUIVO_HISTORICO, "a", encoding="utf-8") as f:
        f.write(f"{id_artigo}\n")

def traduzir_titulo(titulo_original):
    """Traduz o título do artigo para português usando o Google Tradutor."""
    try:
        traducao = GoogleTranslator(source="en", target="pt").translate(titulo_original)
        return traducao
    except Exception as e:
        print(f"⚠️ Não foi possível traduzir o título (usando o original): {e}")
        return None

# ==========================================
# 3. ETAPAS DO FLUXO PRINCIPAL
# ==========================================

def buscar_artigos_cientificos():
    """Busca artigos na Crossref filtrando por grandes editoras e revistas veterinárias."""
    print("🤖 Buscando artigos científicos na Crossref...")

    url = "https://api.crossref.org/works"
    query_termos = "(dog OR cat OR canine OR feline) AND (behavior OR welfare OR ethology)"

    params = {
        "query": query_termos,
        "filter": "type:journal-article,has-abstract:true",
        "rows": 15,
        "sort": "published",
        "order": "desc"
    }

    headers = {
        "User-Agent": "BotPesquisadorPets/1.0 (mailto:seu_email@provedor.com)" # <-- Coloque seu e-mail aqui
    }

    try:
        response = requests.get(url, params=params, headers=headers, timeout=15)

        if response.status_code == 200:
            dados = response.json()
            itens = dados.get("message", {}).get("items", [])
            artigos = []

            fontes_aceitas = ["frontiers", "nature", "springer", "elsevier", "veterinary", "animal", "wiley", "plos"]

            for item in itens:
                titulos = item.get("title", [])
                titulo = titulos[0] if titulos else "Título indisponível"
                url_artigo = item.get("URL", "Sem link disponível")
                id_artigo = item.get("DOI", url_artigo)

                container_title = "".join(item.get("container-title", [])).lower()
                publisher = item.get("publisher", "").lower()

                valido = any(termo in container_title or termo in publisher for termo in fontes_aceitas)

                if valido:
                    artigos.append({
                        "paperId": id_artigo,
                        "title": titulo,
                        "url": url_artigo
                    })

                    if len(artigos) >= MAX_ARTIGOS_POR_EXECUCAO:
                        break

            return artigos
        else:
            print(f"❌ Erro na API da Crossref: Status {response.status_code}")
            return []
    except Exception as e:
        print(f"❌ Falha de conexão ao buscar artigos na Crossref: {e}")
        return []

def enviar_artigo_telegram(titulo_original, titulo_traduzido, url_artigo):
    """Formata, protege caracteres HTML e envia a mensagem no Telegram. Retorna True se funcionou."""
    url_telegram = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"

    titulo_orig_seguro = html.escape(titulo_original)
    url_segura = html.escape(url_artigo)

    if titulo_traduzido:
        titulo_trad_seguro = html.escape(titulo_traduzido)
        corpo_titulo = (
            f"📄 <b>{titulo_trad_seguro}</b>\n"
            f"<i>(Original: {titulo_orig_seguro})</i>"
        )
    else:
        corpo_titulo = f"📄 <b>{titulo_orig_seguro}</b>"

    mensagem = f"{corpo_titulo}\n\n<b>🔗 Link:</b> {url_segura}"

    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": mensagem,
        "parse_mode": "HTML"
    }

    try:
        res = requests.post(url_telegram, json=payload, timeout=10)
        if res.status_code == 200:
            print(f"✅ Enviado: {titulo_original[:50]}...")
            return True
        else:
            print(f"❌ Falha ao enviar para o Telegram: {res.text}")
            return False
    except Exception as e:
        print(f"❌ Erro de conexão com o Telegram: {e}")
        return False

def executar_bot():
    artigos_vistos = carregar_artigos_vistos()
    lista_artigos = buscar_artigos_cientificos()

    if not lista_artigos:
        print("📭 Nenhum artigo retornado na busca atual.")
        return

    novos_artigos_enviados = 0

    for artigo in lista_artigos:
        id_artigo = artigo.get("paperId")
        titulo = artigo.get("title")
        url_original = artigo.get("url")

        if id_artigo in artigos_vistos:
            print(f"⏭️ Ignorando artigo já visto anteriormente: {titulo[:40]}...")
            continue

        titulo_traduzido = traduzir_titulo(titulo)
        enviado = enviar_artigo_telegram(titulo, titulo_traduzido, url_original)

        if enviado:
            salvar_novo_artigo(id_artigo)
            novos_artigos_enviados += 1

        time.sleep(2)

    print(f"\n🎉 Varredura concluída! {novos_artigos_enviados} novos artigos enviados.")

if __name__ == "__main__":
    executar_bot()
