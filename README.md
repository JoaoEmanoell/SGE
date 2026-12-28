
# 📦 SGE — Sistema de Gestão de Estoque

## 🌐 Demonstração Online

O SGE está disponível publicamente, hospedado no **Render**, com banco de dados **PostgreSQL no Neon**.

🔗 **[Acessar o SGE Online](https://sge-backend-ihag.onrender.com/)**

### Tecnologias de produção
- **Render:** hospedagem da aplicação.
- **Neon PostgreSQL:** banco de dados gerenciado.
- **Docker:** conteinerização.
- **Gunicorn:** servidor WSGI.
- **WhiteNoise:** gerenciamento dos arquivos estáticos.
- **HTTPS:** conexão segura.

### Acesso à demonstração

O sistema possui um usuário de demonstração com permissões limitadas para visualizar as funcionalidades sem acesso administrativo.

**Observação:** por utilizar hospedagem gratuita, o primeiro acesso pode demorar enquanto o servidor é reativado.

[![SGE - Testes Automatizados](https://github.com/JoaoEmanoell/SGE/actions/workflows/tests.yml/badge.svg)](https://github.com/JoaoEmanoell/SGE/actions/workflows/tests.yml)

Sistema web de gestão de estoque desenvolvido com **Python e Django**,
voltado ao gerenciamento de produtos, fornecedores, marcas,
categorias e movimentações de estoque.

O SGE possui dashboard gerencial, API REST, autenticação JWT,
controle de permissões, preservação do histórico financeiro,
integração entre serviços por webhooks e análise de indicadores
com inteligência artificial na nuvem.

O projeto utiliza PostgreSQL, Docker, GitHub Actions,
Render, Neon e GroqCloud, aplicando conceitos de arquitetura
de software, confiabilidade, automação e integração contínua.

## 🚀 Funcionalidades

- Preservação do histórico financeiro com Price Snapshot.
- Integração com serviço independente de notificações.
- Transactional Outbox para persistência de eventos.
- Retentativas automáticas com backoff exponencial.
- Idempotência no recebimento de webhooks.
- Controle de concorrência no processamento de eventos.
- Processamento agendado com GitHub Actions.
- Agente de inteligência artificial integrado à GroqCloud.
- Cálculo de cobertura estimada de estoque.
- Resumo financeiro calculado pelo backend.
- Identificação de histórico financeiro incompleto.
- Tratamento seguro da renderização das respostas da IA.

## 🛠️ Tecnologias utilizadas

### Back-end
- Python 3.12
- Django 6.1
- Django REST Framework
- Simple JWT

### Banco de dados
- SQLite
- PostgreSQL 18

### Front-end
- HTML5
- CSS3
- JavaScript
- Bootstrap
- Chart.js

### Ferramentas e infraestrutura
- Docker
- Docker Compose
- Python Decouple
- Flake8
- Autopep8
- Git e GitHub

## 📂 Estrutura do projeto

## 🏗️ Arquitetura do sistema

O SGE integra serviços independentes utilizando eventos,
webhooks autenticados e processamento assíncrono de entregas.

```mermaid
flowchart TD
    A[Usuário] --> B[SGE - Django]
    B --> C[(PostgreSQL - Neon)]
    C --> D[Transactional Outbox]
    E[GitHub Actions] --> F[Processador Outbox]
    D --> F
    F -->|Webhook autenticado| G[Notify Service]
    G --> H[(PostgreSQL - Notify)]
    B --> I[SGE Agent]
    I --> J[GroqCloud - GPT OSS 20B]
    J --> I
    I --> B
```

### Transactional Outbox

Os eventos de saída de estoque são persistidos junto com
a transação de negócio, permitindo que a entrega ao serviço
Notify seja realizada posteriormente.

Características:

- Persistência de eventos no PostgreSQL.
- Identificadores únicos por evento.
- Retentativas automáticas com backoff exponencial.
- Controle de concorrência com leases temporários.
- Registro de tentativas, erros e confirmação de envio.
- Recebimento idempotente pelo serviço Notify.
- Processamento por comando Django e endpoint autenticado.

O padrão oferece entrega com possibilidade de repetição
(at-least-once), enquanto a idempotência reduz o risco
de efeitos duplicados.

### Processamento de eventos

O processamento pode ser executado manualmente:

```bash
python manage.py process_outbox
```

Em produção, o GitHub Actions possui um workflow
configurado para executar o processamento periodicamente.

### Serviço de notificações

O Notify é uma aplicação independente responsável
pelo recebimento e armazenamento de eventos do SGE.

- Repositório: https://github.com/JoaoEmanoell/notify
- Hospedagem: Render
- Banco de dados: PostgreSQL no Neon

## 🤖 Inteligência artificial — SGE Agent

O agente utiliza inteligência artificial na nuvem
para interpretar indicadores de estoque e vendas.

### Tecnologias

- GroqCloud
- OpenAI Python SDK
- Modelo: `openai/gpt-oss-20b`

### Funcionalidades

- Análise de estoque e movimentações recentes.
- Identificação de produtos com menor cobertura estimada.
- Sugestões de avaliação de reposição.
- Identificação de produtos sem vendas recentes.
- Resumo financeiro determinístico.
- Tratamento de históricos financeiros incompletos.

Os cálculos financeiros são realizados pelo backend,
enquanto a inteligência artificial interpreta os dados
e apresenta recomendações.

As recomendações possuem caráter consultivo e devem
ser avaliadas pelo usuário.

### Configuração

```env
OPENAI_API_KEY=SUA_CHAVE_GROQ
OPENAI_BASE_URL=https://api.groq.com/openai/v1
OPENAI_MODEL=openai/gpt-oss-20b
```

A integração não depende de ngrok ou de um servidor
de inteligência artificial executado no computador local.

A disponibilidade da análise depende do provedor externo
e dos limites de utilização da API.

## ⚙️ Instalação e execução local

Esta opção utiliza Python e SQLite, sem necessidade de Docker.

### 1. Clone o repositório

```bash
git clone https://github.com/JoaoEmanoell/SGE.git
cd SGE
```

### 2. Crie um ambiente virtual

```bash
python -m venv venv
```

### 3. Ative o ambiente virtual

**Windows (CMD):**

```cmd
venv\Scripts\activate
```

**Windows (PowerShell):**

```powershell
.\venv\Scripts\Activate.ps1
```

**Linux ou macOS:**

```bash
source venv/bin/activate
```

### 4. Instale as dependências

```bash
pip install -r requirements.txt
```

### 5. Configure as variáveis de ambiente

Crie um arquivo `.env` na raiz do projeto utilizando `.env.example` como referência.

Gere uma chave secreta:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Configure o `.env`:

```env
SECRET_KEY=SUA_CHAVE_SECRETA
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
USE_POSTGRES=False
```

Com `USE_POSTGRES=False`, a aplicação utiliza SQLite.

> Mantenha chaves, senhas e outras configurações sensíveis fora do repositório público.

### 6. Execute as migrações

```bash
python manage.py migrate
```

### 7. Crie um superusuário

```bash
python manage.py createsuperuser
```

### 8. Inicie o servidor

```bash
python manage.py runserver
```

Acesse:

http://127.0.0.1:8000/

---

## 🐳 Docker e Docker Compose

O SGE também pode ser executado utilizando **Docker e Docker Compose**, com a aplicação Django e o banco PostgreSQL em contêineres separados.

Essa configuração facilita a preparação do ambiente de desenvolvimento, o gerenciamento dos serviços e a persistência dos dados.

### Pré-requisitos

- Docker Desktop ou Docker Engine instalado.
- Docker Engine em execução.
- Docker Compose disponível.
- Arquivo `.env` configurado.

### 1. Clone o repositório

```bash
git clone https://github.com/JoaoEmanoell/SGE.git
cd SGE
```

### 2. Configure as variáveis de ambiente

Copie o arquivo `.env.example` para `.env`.

No Windows (CMD):

```cmd
copy .env.example .env
```

No Linux ou macOS:

```bash
cp .env.example .env
```

Abra o `.env` e configure as variáveis necessárias:

```env
SECRET_KEY=SUA_CHAVE_SECRETA
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

POSTGRES_DB=sge
POSTGRES_USER=postgres
POSTGRES_PASSWORD=DEFINA_UMA_SENHA_FORTE
POSTGRES_HOST=sge_db
POSTGRES_PORT=5432
```

A configuração `USE_POSTGRES=True` é aplicada ao serviço Django pelo `docker-compose.yml`.

> Substitua os valores de exemplo antes da execução. Nunca envie o arquivo `.env` para o GitHub.

### 3. Construir e iniciar os serviços

Na raiz do projeto, execute:

```bash
docker compose up -d --build
```

O Docker Compose configura dois serviços:

- **sge_web:** aplicação Django.
- **sge_db:** banco de dados PostgreSQL 18.

O Django aguarda a verificação de saúde do PostgreSQL antes de iniciar.

### 4. Verificar os contêineres

```bash
docker compose ps
```

Para acompanhar os logs da aplicação:

```bash
docker compose logs --tail=40 sge_web
```

Para acompanhar os logs do PostgreSQL:

```bash
docker compose logs --tail=40 sge_db
```

### 5. Executar as migrações

```bash
docker compose exec sge_web python manage.py migrate
```

O Dockerfile também executa as migrações durante a inicialização da aplicação.

### 6. Criar um superusuário

```bash
docker compose exec sge_web python manage.py createsuperuser
```

Informe o nome de usuário, e-mail e senha solicitados.

### 7. Acessar a aplicação

Depois de iniciar os serviços, abra:

http://localhost:8000/

Entre com as credenciais do usuário cadastrado.

### 8. Verificar o banco utilizado

Para confirmar que a aplicação está conectada ao PostgreSQL:

```bash
docker compose exec sge_web python manage.py shell -c "from django.db import connection; print('Banco utilizado:', connection.vendor)"
```

Resultado esperado:

```text
Banco utilizado: postgresql
```

### 9. Verificar o Django

```bash
docker compose exec sge_web python manage.py check
```

### 10. Parar os serviços

```bash
docker compose down
```

Esse comando remove os contêineres e a rede criada pelo Compose, preservando os volumes nomeados.

### 11. Iniciar novamente

```bash
docker compose up -d
```

### Persistência de dados

O PostgreSQL utiliza um volume nomeado, `postgres_data`, para armazenar seus dados independentemente do ciclo de vida dos contêineres.

Isso permite preservar as informações ao parar, iniciar ou recriar os serviços.

> **Importante:** evite executar `docker compose down -v`, pois esse comando também remove os volumes declarados pelo Compose e pode apagar os dados armazenados.

### Bancos de dados disponíveis

| Ambiente | Banco de dados |
|----------|----------------|
| Execução local com Python | SQLite |
| Execução com Docker Compose | PostgreSQL 18 |

A escolha do banco de dados é controlada pela configuração `USE_POSTGRES`.

Os dados de SQLite e PostgreSQL são independentes. A mudança entre os bancos não transfere automaticamente os registros existentes.

### Observações

- A configuração Docker é destinada ao desenvolvimento local.
- O servidor de desenvolvimento do Django não deve ser utilizado diretamente em produção.
- Para produção, são necessárias configurações adicionais de segurança, HTTPS e servidor de aplicação adequado.

---

## 🔐 Segurança

O projeto utiliza:

- Autenticação nativa do Django.
- Autenticação JWT para a API REST.
- Controle de acesso por grupos e permissões.
- Variáveis de ambiente para configurações sensíveis.
- Proteção CSRF nos formulários.
- Arquivos sensíveis excluídos do versionamento.
- Separação entre configurações locais e de contêineres.

As configurações sensíveis são carregadas por variáveis de ambiente, evitando a exposição direta de credenciais no código-fonte.

O arquivo `.env` não deve ser enviado ao GitHub.

O arquivo `.dockerignore` também impede que arquivos locais sensíveis sejam copiados para a imagem durante a construção.

---

## 🧹 Qualidade de código

O projeto utiliza **Flake8** e **Autopep8** para análise e padronização do código, seguindo as recomendações da PEP 8.

### Instalação das dependências de desenvolvimento

```bash
pip install -r requirements_dev.txt
```

### Verificação do código

```bash
flake8
```

### Verificação das configurações do Django

```bash
python manage.py check
```

### Formatação do código

```bash
autopep8 --in-place --aggressive arquivo.py
```

O uso dessas ferramentas contribui para melhorar a legibilidade, organização e manutenção do código.

---


## 🧪 Testes automatizados e integração contínua

O SGE possui uma suíte de 253 testes automatizados,
desenvolvidos com Django e Django REST Framework.

- ✅ 253 testes aprovados.
- ✅ 96% de cobertura de código com Coverage.py.
- ✅ GitHub Actions configurado para executar os testes a cada push e pull request.
- ✅ Ambiente de testes utilizando PostgreSQL 18.
- ✅ Proteção da branch `main` com verificações automatizadas.

[![SGE - Testes Automatizados](https://github.com/JoaoEmanoell/SGE/actions/workflows/tests.yml/badge.svg)](https://github.com/JoaoEmanoell/SGE/actions/workflows/tests.yml)


## 📸 Capturas de tela

---

## 🧪 Testes automatizados

O SGE possui uma suíte de testes automatizados utilizando Django e Django REST Framework, executada em ambiente Docker com PostgreSQL.

Os testes ajudam a verificar o funcionamento da aplicação, incluindo operações da API REST e controle de permissões dos usuários.

### Executar todos os testes

```bash
docker compose exec sge_web python manage.py test
```

### Executar testes de permissões dos produtos

```bash
docker compose exec sge_web python manage.py test app.tests.ProductPermissionTestCase -v 2
```

### ✅ Resultado dos testes

| Indicador | Resultado |
|---|---|
| Testes executados | 253 |
| Testes aprovados | 253 |
| Falhas | 0 |
| Tempo de execução | 10,818 segundos |
| Banco de testes | PostgreSQL |

Todos os 253 testes passaram com sucesso na última execução.

O Django utiliza um banco de testes temporário, separado do banco principal, preservando os dados da aplicação.

---


### Dashboard gerencial

Indicadores de estoque, faturamento, lucro bruto e gráficos gerenciais.

![Dashboard](docs/screenshots/dashboard.png)

### Gerenciamento de produtos

Cadastro, consulta, edição e gerenciamento de produtos.

![Produtos](docs/screenshots/products.png)

### Entradas de estoque

Registro de recebimento de mercadorias e atualização automática do estoque.

![Entradas](docs/screenshots/inflows.png)

### Saídas de estoque

Controle de vendas, movimentações e validação da disponibilidade de estoque.

![Saídas](docs/screenshots/outflows.png)

### Histórico de preços — Price Snapshot

Registro dos preços de custo e venda no momento da saída, preservando o histórico financeiro mesmo após reajustes.

![Histórico de preços](docs/screenshots/price_snapshot.png)

### Autenticação de usuários

Interface de login com autenticação e controle de acesso.

![Login](docs/screenshots/login.png)

---

## 📚 Objetivo do projeto

O SGE foi desenvolvido para aprimorar meus conhecimentos em desenvolvimento Back-end com Python e Django, colocando em prática conceitos como:

- Arquitetura e organização de aplicações.
- Modelagem de banco de dados relacional.
- Desenvolvimento de APIs REST.
- Autenticação e autorização de usuários.
- Segurança de aplicações web.
- Implementação de regras de negócio.
- Controle de movimentações de estoque.
- Visualização de dados em dashboards.
- Versionamento com Git e GitHub.
- Conteinerização de aplicações com Docker.
- Orquestração local de serviços com Docker Compose.
- Integração com PostgreSQL e persistência de dados.

O projeto foi desenvolvido durante meus estudos de Django pela PycodeBR, com finalidade educacional e de portfólio profissional.

---

## 👨‍💻 Autor

**João Emanoel Lopes**

Desenvolvedor Python Back-end Júnior

- **GitHub:** https://github.com/JoaoEmanoell
- **LinkedIn:** https://www.linkedin.com/in/joão-emanoel-lopes-1685241a2/

---

⭐ Se este projeto foi útil ou interessante, considere deixar uma estrela no repositório!
