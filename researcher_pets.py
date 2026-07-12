import os #permite que o código acesse variáveis de ambiente
import requests #permite que o código faça requisições HTTP
import time #permite que o código faça pausas temporárias entre as requisições
from pathlib import Path
from dotenv import load_dotenv #permite que o código carregue variáveis de ambiente de um arquivo .env
from deep_translator import GoogleTranslator #tradução gratuita, sem chave de API e sem cota
 
# ==========================================
# 1. CONFIGURAÇÃO
# ==========================================
 
# Descobre o caminho exato da pasta onde o script está salvo
caminho_da_pasta = Path(__file__).resolve().parent
caminho_do_env = caminho_da_pasta / ".env"
 
# Força o carregamento do arquivo usando o caminho completo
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
        f"❌ Variáveis de ambiente ausentes no .env: {', '.join(faltando)}"
    )
 
TELEGRAM_CHAT_ID = int(TELEGRAM_CHAT_ID_RAW)
 
print("--- VERIFICAÇÃO DE VARIÁVEIS DE AMBIENTE ---")
print("Token Telegram encontrado:", bool(TELEGRAM_TOKEN))
print("Chat ID encontrado:", bool(TELEGRAM_CHAT_ID_RAW))
print("---------------------------------------------")
 
ARQUIVO_HISTORICO = "artigos_vistos.txt"
 
# Número máximo de artigos que queremos coletar por execução
MAX_ARTIGOS_POR_EXECUCAO = 10
 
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
 
def traduzir_titulo(titulo_original):
    """
    Traduz o título do artigo para português usando o Google Tradutor
    de forma gratuita (via deep-translator, sem chave de API e sem cota).
    Se a tradução falhar por qualquer motivo (ex: sem internet), retorna
    None e o bot simplesmente envia o título original.
    """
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
    print("🤖 Buscando artigos científicos na Nature e Frontiers via Crossref...")
 
    url = "https://api.crossref.org/works"
 
    # Termos de busca focados em comportamento de cães e gatos
    query_termos = "(dog OR cat OR canine OR feline) AND (behavior OR welfare OR ethology)"
 
    params = {
        "query": query_termos,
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
                url_artigo = item.get("URL", "Sem link disponível")
                id_artigo = item.get("DOI", url_artigo)
 
                # Identifica onde o artigo foi publicado
                container_title = "".join(item.get("container-title", [])).lower()
                publisher = item.get("publisher", "").lower()
 
                # Checa se o artigo pertence a uma das grandes editoras ou revistas do nicho
                valido = any(termo in container_title or termo in publisher for termo in fontes_aceitas)
 
                if valido:
                    artigos.append({
                        "paperId": id_artigo,
                        "title": titulo,
                        "url": url_artigo
                    })
 
                    # Se já encontramos artigos suficientes, podemos parar a busca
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
    """Formata e envia a mensagem com título (original + traduzido, se disponível) e link."""
    url_telegram = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
 
    if titulo_traduzido:
        corpo_titulo = (
            f"📄 <b>{titulo_traduzido}</b>\n"
            f"<i>(Original: {titulo_original})</i>"
        )
    else:
        corpo_titulo = f"📄 <b>{titulo_original}</b>"
 
    mensagem = f"{corpo_titulo}\n\n<b>🔗 Link:</b> {url_artigo}"
 
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": mensagem,
        "parse_mode": "HTML"
    }
 
    try:
        res = requests.post(url_telegram, json=payload, timeout=10)
        if res.status_code == 200:
            print(f"✅ Enviado: {titulo_original[:50]}...")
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
 
    novos_artigos_enviados = 0
 
    for artigo in lista_artigos:
        id_artigo = artigo.get("paperId")
        titulo = artigo.get("title")
        url_original = artigo.get("url")
 
        if id_artigo in artigos_vistos:
            print(f"⏭️ Ignorando artigo já visto anteriormente: {titulo[:40]}...")
            continue
 
        titulo_traduzido = traduzir_titulo(titulo)
        enviar_artigo_telegram(titulo, titulo_traduzido, url_original)
        salvar_novo_artigo(id_artigo)
        novos_artigos_enviados += 1
 
        time.sleep(2) # pequena pausa entre envios para não sobrecarregar as APIs
 
    print(f"\n🎉 Varredura concluída! {novos_artigos_enviados} novos artigos enviados.")
 
if __name__ == "__main__":
    executar_bot()