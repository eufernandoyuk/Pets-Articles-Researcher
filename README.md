# 🐾 Bot de Artigos Científicos sobre Comportamento de Cães e Gatos

Bot em Python que busca artigos científicos recentes sobre comportamento e bem-estar de cães e gatos, resume cada um em português usando a IA do Google Gemini e envia o resultado formatado para um chat do Telegram.

## Como funciona

O fluxo é dividido em 4 etapas:

1. **Busca** — consulta a API pública da [Crossref](https://api.crossref.org) por artigos recentes sobre comportamento, bem-estar e etologia de cães e gatos, filtrando por editoras/revistas de referência (Nature, Frontiers, Springer, Elsevier, Wiley, PLOS, etc).
2. **Filtragem de duplicados** — compara os artigos encontrados com um histórico local (`artigos_vistos.txt`) para não reenviar o mesmo artigo duas vezes.
3. **Resumo com IA** — envia título e abstract de cada artigo novo para o Gemini, que gera uma síntese estruturada em português (objetivo, metodologia, principais descobertas e aplicação prática).
4. **Envio** — publica o resumo formatado (HTML) no chat do Telegram configurado.

## Pré-requisitos

- Python 3.9 ou superior
- Uma chave de API do [Google Gemini](https://ai.google.dev/)
- Um bot do Telegram (criado via [@BotFather](https://t.me/BotFather)) e o `chat_id` de destino

## Instalação

1. Clone ou baixe este repositório.
2. Instale as dependências:

   ```bash
   pip install requests python-dotenv google-genai
   ```

3. Crie um arquivo `.env` na mesma pasta do script, com o seguinte conteúdo:

   ```env
   GEMINI_API_KEY=sua_chave_do_gemini_aqui
   TELEGRAM_TOKEN=seu_token_do_bot_telegram_aqui
   TELEGRAM_CHAT_ID=seu_chat_id_aqui
   ```

   > ⚠️ Nunca compartilhe ou suba o arquivo `.env` para repositórios públicos. Adicione-o ao `.gitignore`.

### Como obter cada credencial

| Variável | Onde conseguir |
|---|---|
| `GEMINI_API_KEY` | [Google AI Studio](https://aistudio.google.com/apikey) |
| `TELEGRAM_TOKEN` | Converse com [@BotFather](https://t.me/BotFather) no Telegram e crie um bot com `/newbot` |
| `TELEGRAM_CHAT_ID` | Envie uma mensagem para o seu bot e acesse `https://api.telegram.org/bot<SEU_TOKEN>/getUpdates` para localizar o campo `chat.id` |

## Uso

Execute o script diretamente:

```bash
python bot_artigos_pets.py
```

Ao rodar, o bot vai:
- Buscar até 5 artigos novos relevantes;
- Ignorar os que já foram enviados anteriormente;
- Gerar um resumo em português para cada artigo novo;
- Enviar cada resumo como uma mensagem separada no Telegram (com um intervalo de 5 segundos entre envios).

## Automatizando a execução

Para rodar o bot periodicamente (ex: uma vez por dia), você pode agendar com **cron** (Linux/macOS):

```bash
# Executa todos os dias às 08:00
0 8 * * * /usr/bin/python3 /caminho/completo/para/bot_artigos_pets.py
```

Ou usar o **Agendador de Tarefas** no Windows, ou serviços como GitHub Actions.

## Estrutura do projeto

```
.
├── bot_artigos_pets.py     # Script principal do bot
├── .env                     # Variáveis de ambiente (não versionar)
├── artigos_vistos.txt       # Histórico de artigos já enviados (gerado automaticamente)
└── README.md                # Este arquivo
```

## Possíveis melhorias futuras

- [ ] Suporte a múltiplos chats/canais de destino
- [ ] Persistir o histórico em um banco de dados em vez de `.txt`
- [ ] Adicionar retries automáticos em caso de falha de rede
- [ ] Permitir configurar os termos de busca via variável de ambiente

## Licença

Este projeto é de uso livre para fins pessoais e educacionais.
