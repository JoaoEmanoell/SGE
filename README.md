
# 📦 SGE — Sistema de Gestão de Estoque

Sistema web de gestão de estoque desenvolvido com **Python e Django**, voltado ao gerenciamento de produtos, fornecedores, marcas, categorias e movimentações de estoque.

O projeto conta com dashboard gerencial, API REST, autenticação JWT, controle de usuários e permissões de acesso, além de suporte à execução em contêiner Docker.

## 🚀 Funcionalidades

- Dashboard com indicadores e gráficos gerenciais.
- Cadastro, edição, consulta e exclusão de produtos.
- Gerenciamento de marcas e categorias.
- Gerenciamento de fornecedores.
- Controle de entradas e saídas de estoque.
- Atualização automatizada do estoque.
- Indicadores de vendas e lucratividade.
- Autenticação de usuários.
- Controle de grupos e permissões.
- API REST com autenticação JWT.
- Filtros de pesquisa e paginação.
- Proteção de configurações sensíveis com variáveis de ambiente.
- Execução da aplicação em ambiente Docker.

## 🛠️ Tecnologias utilizadas

### Back-end
- Python
- Django
- Django REST Framework
- Simple JWT
- SQLite

### Front-end
- HTML5
- CSS3
- JavaScript
- Bootstrap
- Chart.js

### Ferramentas e infraestrutura
- Docker
- Python Decouple
- Flake8
- Autopep8
- Git e GitHub

## 📂 Estrutura do projeto

```text
sge/
├── app/
├── authentication/
├── brands/
├── categories/
├── inflows/
├── outflows/
├── products/
├── suppliers/
├── docs/
│   └── screenshots/
├── .env.example
├── .flake8
├── .gitignore
├── manage.py
├── requirements.txt
├── requirements_dev.txt
└── README.md
```

> O Dockerfile deve estar presente na raiz do projeto para permitir a construção da imagem Docker.

## ⚙️ Instalação e execução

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

**Windows:**

```powershell
.\venv\Scripts\activate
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

Crie um arquivo `.env` na raiz do projeto, utilizando o arquivo `.env.example` como referência.

Gere uma chave secreta:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Configure o arquivo `.env`:

```env
SECRET_KEY=SUA_CHAVE_SECRETA
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
```

> Mantenha suas chaves e configurações sensíveis fora do repositório público.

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

## 🐳 Docker

O projeto também pode ser executado utilizando Docker, permitindo rodar a aplicação em um ambiente isolado e facilitando a configuração do ambiente de desenvolvimento.

### Pré-requisitos

- Docker Desktop ou Docker Engine instalado.
- Docker Engine em execução.
- Dockerfile configurado na raiz do projeto.
- Variáveis de ambiente necessárias configuradas.

### 1. Construir a imagem Docker

Na raiz do projeto, execute:

```bash
docker build -t sge:0.1 .
```

### 2. Executar o contêiner

```bash
docker run --name sge_service -p 8000:8000 --env-file .env sge:0.1
```

Esse comando:

- Cria um contêiner chamado `sge_service`.
- Utiliza a imagem `sge:0.1`.
- Mapeia a porta 8000 do computador para a porta 8000 do contêiner.
- Carrega as variáveis de ambiente definidas no arquivo `.env`.

> O comando pressupõe que o Dockerfile esteja configurado para iniciar o Django em `0.0.0.0:8000`.

### 3. Acessar a aplicação

Após iniciar o contêiner, abra:

http://localhost:8000/

### 4. Verificar os contêineres

```bash
docker ps
```

Para visualizar os logs:

```bash
docker logs sge_service
```

### 5. Parar o contêiner

No terminal em que o contêiner estiver executando, pressione:

`Ctrl + C`

Ou execute em outro terminal:

```bash
docker stop sge_service
```

### 6. Iniciar novamente

```bash
docker start -a sge_service
```

### 7. Remover o contêiner

Caso precise recriar o ambiente:

```bash
docker rm -f sge_service
```

Depois, execute novamente o comando de criação do contêiner.

### 8. Executar comandos do Django no contêiner

Verificar configurações:

```bash
docker exec sge_service python manage.py check
```

Executar migrações:

```bash
docker exec sge_service python manage.py migrate
```

Criar um superusuário:

```bash
docker exec -it sge_service python manage.py createsuperuser
```

> Esses comandos pressupõem que o contêiner esteja em execução e que o diretório de trabalho configurado no Dockerfile contenha o arquivo `manage.py`.

### Persistência de dados

O projeto utiliza SQLite durante o desenvolvimento.

Sem um volume Docker ou outra estratégia de persistência, dados gravados dentro do contêiner podem ser perdidos quando ele for removido.

Para manter os dados entre recriações, configure um volume persistente para o arquivo do banco de dados.

---

## 🔐 Segurança

O projeto utiliza:

- Autenticação nativa do Django.
- Autenticação JWT para a API REST.
- Controle de acesso por grupos e permissões.
- Variáveis de ambiente para configurações sensíveis.
- Proteção CSRF nos formulários.
- Arquivos sensíveis excluídos do versionamento.

As configurações sensíveis são armazenadas em variáveis de ambiente, evitando expor credenciais diretamente no código-fonte.

O arquivo `.env` não deve ser enviado ao GitHub.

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

## 📸 Capturas de tela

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
- Execução de aplicações em contêineres Docker.

O projeto foi desenvolvido durante meus estudos de Django pela PycodeBR, com finalidade educacional e de portfólio profissional.

---

## 👨‍💻 Autor

**João Emanoel Lopes**

Desenvolvedor Python Back-end Júnior

- **GitHub:** https://github.com/JoaoEmanoell
- **LinkedIn:** https://www.linkedin.com/in/joão-emanoel-lopes-1685241a2/

---

⭐ Se este projeto foi útil ou interessante, considere deixar uma estrela no repositório!
