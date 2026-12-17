# Usa a imagem oficial do Python 3.13 como base
FROM python:3.13-slim

# Define o diretório de trabalho dentro do container
WORKDIR /app

# Instala o uv (gerenciador de pacotes rápido)
RUN pip install --no-cache-dir uv

# Copia os arquivos de dependências para o container
COPY pyproject.toml uv.lock ./

# Instala as dependências do projeto usando uv
RUN uv pip install --system --no-cache -r pyproject.toml

# Copia o restante do código do projeto para o diretório de trabalho no container
COPY . .

# Expõe a porta padrão do Django (8000) para permitir acesso externo
EXPOSE 8000

# Define o módulo de settings para produção
ENV DJANGO_SETTINGS_MODULE=comuna.settings.production

# Define o comando padrão para iniciar o servidor
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
