# 📦 SGE - Sistema de Gestão de Estoque

Sistema web de gestão de estoque desenvolvido com Python e Django,
voltado ao gerenciamento de produtos, fornecedores, marcas,
categorias e movimentações de estoque.

O projeto conta com dashboard gerencial, API REST, autenticação JWT,
controle de usuários e permissões de acesso.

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

## 🛠️ Tecnologias utilizadas

- Python
- Django
- Django REST Framework
- Simple JWT
- SQLite
- HTML5
- CSS3
- JavaScript
- Bootstrap
- Chart.js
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
├── .env.example
├── .flake8
├── .gitignore
├── manage.py
├── requirements.txt
├── requirements_dev.txt
└── README.md
```

## ⚙️ Instalação e execução

### 1. Clone o repositório

```bash
git clone https://github.com/JoaoEmanoell/sge.git
cd sge
```

### 2. Crie um ambiente virtual

```bash
python -m venv venv
```

### 3. Ative o ambiente virtual

Windows:

```powershell
.\venv\Scripts\Activate
```

Linux ou macOS:

```bash
source venv/bin/activate
```

### 4. Instale as dependências

```bash
pip install -r requirements.txt
```

### 5. Configure as variáveis de ambiente

Crie um arquivo `.env` na raiz do projeto, utilizando
o arquivo `.env.example` como referência.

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

Acesse: http://127.0.0.1:8000/

## 🔐 Segurança

O projeto utiliza:

- Autenticação nativa do Django.
- Autenticação JWT para a API REST.
- Controle de acesso por grupos e permissões.
- Variáveis de ambiente para configurações sensíveis.
- Proteção CSRF nos formulários.
- Arquivos sensíveis excluídos do versionamento.

## 🧹 Qualidade de código

O projeto utiliza Flake8 e Autopep8 para análise e
padronização do código conforme as recomendações da PEP 8.

Instalação das dependências de desenvolvimento:

```bash
pip install -r requirements_dev.txt
```

Verificação do código:

```bash
flake8
python manage.py check
```

## 📚 Objetivo do projeto

Projeto desenvolvido para aprimorar conhecimentos em
desenvolvimento Back-end com Python e Django, aplicando
conceitos de arquitetura de software, banco de dados,
APIs REST, autenticação, segurança e regras de negócio.

Desenvolvido durante os estudos de Django da PycodeBR,
com finalidade educacional e de portfólio profissional.

## 👨‍💻 Autor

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

**João Emanoel Lopes**

Desenvolvedor Python Back-end Júnior

- GitHub: https://github.com/JoaoEmanoell
- LinkedIn: https://www.linkedin.com/in/joão-emanoel-lopes-1685241a2/