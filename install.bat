@echo off
TITLE Instalador GuardaArquivosLab
echo ======================================================
echo    INSTALADOR AUTOMATICO - GUARDA ARQUIVOS LAB
echo ======================================================

:: 1. Verifica se o Python está instalado
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [!] Python nao encontrado. Por favor, instale o Python 3.x antes de continuar.
    pause
    exit
)

:: 2. Instala as dependências
echo [*] Instalando bibliotecas necessarias...
pip install python-dotenv

:: 3. Cria o arquivo .env se não existir
if not exist .env (
    echo [!] Criando arquivo .env de exemplo...
    copy .env.example .env
    echo [!] ATENCAO: Edite o arquivo .env com as credenciais da rede escolar!
)

:: 4. Instrução para Inicialização
echo [*] Configurando para iniciar com o Windows...
echo [i] Para que o script rode sozinho:
echo     1. Pressione Win+R, digite "shell:startup"
echo     2. Crie um atalho do arquivo 'script_guarda_arquivos.pyw' nesta pasta.
echo.
echo ======================================================
echo INSTALACAO CONCLUIDA!
pause