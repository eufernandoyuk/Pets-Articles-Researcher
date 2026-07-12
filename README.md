# 🐾 Bot de Artigos Científicos sobre Comportamento de Cães e Gatos

Bot em Python que busca artigos científicos recentes sobre comportamento e bem-estar de cães e gatos e envia **título (traduzido) + link** para um chat do Telegram. Simples, rápido e sem depender de nenhuma API paga ou com limite de cota.

## Como funciona

O fluxo é dividido em 3 etapas:

1. **Busca** — consulta a API pública da [Crossref](https://api.crossref.org) por artigos recentes sobre comportamento, bem-estar e etologia de cães e gatos, filtrando por editoras/revistas de referência (Nature, Frontiers, Springer, Elsevier, Wiley, PLOS, etc).
2. **Filtragem de duplicados** — compara os artigos encontrados com um histórico local (`artigos_vistos.txt`) para não reenviar o mesmo artigo duas vezes.
3. **Tradução e envio** — traduz o título do artigo para português (gratuitamente, via `deep-translator`) e envia o título original + traduzido + link para o Telegram.

> ℹ️ Este bot **não usa mais nenhuma IA generativa** (Gemini, OpenAI, etc). A tradução é feita via um serviço gratuito e não requer chave de API nem está sujeita a limite de cota como as IAs generativas.

## Pré-requisitos

- Python 3.9 ou superior
- Um bot do Telegram (criado via [@BotFather](https://t.me/BotFather)) e o `chat_id` de destino
- Conexão com a internet (necessária tanto para a Crossref quanto para o serviço de tradução)

## Instalação

1. Clone ou baixe este repositório.
2. Instale as dependências:

   ```bash
   pip install requests python-dotenv deep-translator
   ```

3. Crie um arquivo `.env` na mesma pasta do script, com o seguinte conteúdo:

   ```env
   TELEGRAM_TOKEN=seu_token_do_bot_telegram_aqui
   TELEGRAM_CHAT_ID=seu_chat_id_aqui
   ```

   > ⚠️ Nunca compartilhe ou suba o arquivo `.env` para repositórios públicos. Adicione-o ao `.gitignore`.

### Como obter cada credencial

| Variável | Onde conseguir |
|---|---|
| `TELEGRAM_TOKEN` | Converse com [@BotFather](https://t.me/BotFather) no Telegram e crie um bot com `/newbot` |
| `TELEGRAM_CHAT_ID` | Envie uma mensagem para o seu bot e acesse `https://api.telegram.org/bot<SEU_TOKEN>/getUpdates` para localizar o campo `chat.id` |

## Uso

Execute o script diretamente:

```bash
python bot_artigos_pets.py
```

Ao rodar, o bot vai:
- Buscar até 5 artigos novos relevantes na Crossref;
- Ignorar os que já foram enviados anteriormente;
- Traduzir o título de cada artigo novo para português;
- Enviar cada artigo (título original + traduzido + link) como uma mensagem separada no Telegram.

Exemplo de mensagem enviada:

```
📄 Mudanças comportamentais em um felino: relato de caso
(Original: Case Report: Behavioural Changes in a Feline...)

🔗 Link: https://doi.org/...
```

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

## Sobre a tradução gratuita

A tradução usa a biblioteca [`deep-translator`](https://github.com/nidhaloff/deep-translator), que consulta o endpoint público (não oficial) do Google Tradutor. Isso significa:

- ✅ Não precisa de chave de API nem cadastro;
- ✅ Sem custo e, na prática, sem limite de cota para o volume deste bot (poucos títulos por execução);
- ⚠️ Por não ser uma API oficial, o Google pode eventualmente bloquear ou limitar requisições em excesso — improvável para o uso pretendido aqui (poucos títulos por dia), mas se acontecer, o bot simplesmente envia o título original sem tradução (não trava nem gera erro).

## Possíveis melhorias futuras

- [ ] Suporte a múltiplos chats/canais de destino
- [ ] Persistir o histórico em um banco de dados em vez de `.txt`
- [ ] Adicionar retries automáticos em caso de falha de rede
- [ ] Permitir configurar os termos de busca via variável de ambiente
- [ ] Trocar `deep-translator` por outra engine de tradução gratuita (LibreTranslate, MyMemory) caso o Google bloqueie o uso

## Licença

Este projeto é de uso livre para fins pessoais e educacionais.
