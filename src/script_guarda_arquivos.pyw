import os
import shutil
import re
import time
import subprocess
import threading
import logging
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from typing import List, Optional

# Tenta importar python-dotenv para suporte a variáveis de ambiente via arquivo .env
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# =============================================================================
# CONFIGURAÇÕES TÉCNICAS
# =============================================================================

@dataclass(frozen=True)
class Config:
    """Configurações globais do sistema de backup."""
    REDE_USER: str = os.getenv("REDE_USER", "usuario_padrao")
    REDE_PASS: str = os.getenv("REDE_PASS", "senha_padrao")
    
    CAMINHOS_REDE: List[str] = field(default_factory=lambda: [
        r"\\srv\dadosalunos",
        r"\\192.168.1.225\dadosalunos",
        r"\\192.168.0.225\dadosalunos"
    ])
    
    NOME_ARQUIVO_CONFIG: str = ".curso_atual.txt"
    INTERVALO_SEGUNDOS: int = 600
    PASTA_BASE_SISTEMA: str = r"C:\GuardaArquivosLab"
    PASTA_LOGS: str = os.path.join(PASTA_BASE_SISTEMA, "logs")
    STATUS_FILE_TEMPLATE: str = os.path.join(PASTA_LOGS, "status_{data}.txt")

CONFIG = Config()

# Configuração de Logging do Python
os.makedirs(CONFIG.PASTA_LOGS, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(levelname)s: %(message)s',
    handlers=[
        logging.FileHandler(os.path.join(CONFIG.PASTA_LOGS, "sistema.log"), encoding='utf-8'),
        logging.StreamHandler()
    ]
)

def log_terminal(mensagem: str, level: str = "info"):
    """
    Registra uma mensagem nos logs do sistema e no terminal.

    Args:
        mensagem (str): Texto a ser registrado.
        level (str): Nível do log (info, error, warning).
    """
    if level == "error":
        logging.error(mensagem)
    elif level == "warning":
        logging.warning(mensagem)
    else:
        logging.info(mensagem)


def get_origens() -> List[str]:
    """
    Localiza as pastas de origem dos arquivos (Desktop e Documentos).
    Suporta detecção automática de pastas do OneDrive no Windows.

    Returns:
        List[str]: Lista de caminhos absolutos das pastas encontradas.
    """
    log_terminal("Buscando pastas de origem (Desktop/Documentos)...")
    
    # Caminhos padrão do usuário
    origens = [
        os.path.abspath(os.path.expanduser(r"~\Desktop")),
        os.path.abspath(os.path.expanduser(r"~\Documents"))
    ]
    
    # Detecção de OneDrive
    one_drive = os.getenv('OneDrive') or os.getenv('OneDriveConsumer')
    if one_drive:
        for sub in ['Desktop', 'Documents']:
            p = os.path.join(one_drive, sub)
            if os.path.exists(p) and p not in origens:
                origens.append(p)
                log_terminal(f"   → OneDrive detectado: {p}")
    
    # Filtrar apenas pastas existentes
    origens_validas = [p for p in origens if os.path.exists(p)]
    log_terminal(f"Total de pastas de origem identificadas: {len(origens_validas)}")
    return origens_validas


def conectar_rede(caminho: str) -> bool:
    """
    Tenta mapear ou verificar a conexão com um caminho de rede.

    Args:
        caminho (str): Caminho UNC da rede (ex: \\servidor\pasta).

    Returns:
        bool: True se o caminho estiver acessível, False caso contrário.
    """
    log_terminal(f"Verificando acesso à rede: {caminho}")
    
    if os.path.exists(caminho):
        log_terminal(f"   → Conexão ativa com {caminho}")
        return True
    
    # Tenta conectar usando net use se o ambiente for Windows
    comando = f'net use "{caminho}" "{CONFIG.REDE_PASS}" /user:"{CONFIG.REDE_USER}"'
    try:
        resultado = subprocess.run(
            comando, 
            shell=True, 
            stdout=subprocess.PIPE, 
            stderr=subprocess.PIPE, 
            timeout=15,
            text=True
        )
        if os.path.exists(caminho):
            log_terminal(f"   → Conexão estabelecida com sucesso: {caminho}")
            return True
        else:
            if resultado.stderr:
                log_terminal(f"   → Erro na conexão: {resultado.stderr.strip()}", level="warning")
    except Exception as e:
        log_terminal(f"   → Falha ao executar comando de rede: {e}", level="error")
    
    return False


def obter_caminho_ativo() -> Optional[str]:
    """
    Itera pelos caminhos de rede configurados e retorna o primeiro disponível.

    Returns:
        Optional[str]: O primeiro caminho acessível ou None se nenhum estiver disponível.
    """
    log_terminal("Iniciando busca por servidor de backup ativo...")
    for caminho in CONFIG.CAMINHOS_REDE:
        if conectar_rede(caminho):
            log_terminal(f"✅ Servidor selecionado: {caminho}")
            return caminho
    log_terminal("❌ Nenhum servidor de backup disponível no momento.", level="error")
    return None


def ler_curso_ativo(caminho_raiz: str, matricula: str) -> Optional[str]:
    """
    Lê o arquivo de configuração do aluno para identificar o curso atual.

    Args:
        caminho_raiz (str): Caminho base da rede.
        matricula (str): Matrícula do aluno.

    Returns:
        Optional[str]: Nome do curso ou None se não encontrado.
    """
    caminho_config = os.path.join(caminho_raiz, matricula, CONFIG.NOME_ARQUIVO_CONFIG)
    if os.path.exists(caminho_config):
        try:
            with open(caminho_config, 'r', encoding='utf-8') as f:
                curso = f.readline().strip()
                return curso if curso else None
        except Exception as e:
            log_terminal(f"Erro ao ler curso para matrícula {matricula}: {e}", level="warning")
    return None


def validar_matricula(nome: str) -> Optional[str]:
    """
    Valida se o nome de um arquivo/pasta contém uma matrícula válida (8000-9999).

    Args:
        nome (str): Nome do item a ser validado.

    Returns:
        Optional[str]: A matrícula encontrada ou None se inválida.
    """
    match = re.search(r"(\d{4})", nome)
    if match:
        numero = int(match.group(1))
        if 8000 <= numero <= 9999:
            return str(numero)
    return None


def resolver_conflito(caminho_final: str) -> str:
    """
    Resolve conflitos de nomes de arquivos adicionando um sufixo temporal.

    Args:
        caminho_final (str): Caminho onde o arquivo deveria ser salvo.

    Returns:
        str: Novo caminho com sufixo caso o original já exista.
    """
    if not os.path.exists(caminho_final):
        return caminho_final
    
    base, ext = os.path.splitext(caminho_final)
    timestamp = datetime.now().strftime("%H%M%S")
    return f"{base}_COPY_{timestamp}{ext}"


def update_status_file(lines: List[str]):
    """
    Gera um relatório de status consolidado para o dia atual.

    Args:
        lines (List[str]): Linhas de informação para o relatório.
    """
    try:
        hoje = datetime.now().strftime("%Y-%m-%d")
        status_file = CONFIG.STATUS_FILE_TEMPLATE.format(data=hoje)
        
        with open(status_file, 'w', encoding='utf-8') as f:
            f.write("╔══════════════════════════════════════════════════════════╗\n")
            f.write("║            STATUS - GUARDA ARQUIVOS LAB                  ║\n")
            f.write(f"║ Relatório de: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}          ║\n")
            f.write("╠══════════════════════════════════════════════════════════╣\n")
            for line in lines:
                f.write(f"  • {line}\n")
            f.write("╚══════════════════════════════════════════════════════════╝\n")
            f.write(f"\nPróxima execução automática em {CONFIG.INTERVALO_SEGUNDOS//60} minutos.\n")
            
        log_terminal(f"Relatório de status atualizado: {status_file}")
    except Exception as e:
        log_terminal(f"Erro ao gerar arquivo de status: {e}", level="error")


def varredura():
    """
    Executa o processo principal de busca e movimentação de arquivos.
    """
    log_terminal("=" * 70)
    log_terminal("INICIANDO PROCESSO DE BACKUP")
    log_terminal("=" * 70)

    moved_count = 0
    error_count = 0
    itens_detalhes = []

    try:
        destino_raiz = obter_caminho_ativo()
        if not destino_raiz:
            update_status_file(["FALHA: Sem conexão com servidores de rede"])
            return

        origens = get_origens()

        for pasta_origem in origens:
            log_terminal(f"Escaneando pasta: {pasta_origem}")
            
            try:
                itens = os.listdir(pasta_origem)
            except PermissionError:
                log_terminal(f"Sem permissão para acessar: {pasta_origem}", level="warning")
                continue

            for item in itens:
                # Ignora arquivos ocultos ou atalhos
                if item.startswith('.') or item.endswith('.lnk'):
                    continue

                matricula = validar_matricula(item)
                if not matricula:
                    continue

                log_terminal(f"   → Item identificado: {item} (Matrícula: {matricula})")

                # Define estrutura de pastas no destino (Matrícula/Curso)
                curso_ativo = ler_curso_ativo(destino_raiz, matricula)
                pasta_destino = os.path.join(destino_raiz, matricula, curso_ativo) if curso_ativo else os.path.join(destino_raiz, matricula)

                os.makedirs(pasta_destino, exist_ok=True)

                caminho_origem_completo = os.path.join(pasta_origem, item)
                caminho_final = resolver_conflito(os.path.join(pasta_destino, item))

                try:
                    shutil.move(caminho_origem_completo, caminho_final)
                    moved_count += 1
                    rel_path = os.path.relpath(caminho_final, destino_raiz)
                    itens_detalhes.append(f"{item} → {rel_path}")
                    log_terminal(f"   ✅ Movido com sucesso: {item}")
                except Exception as e:
                    error_count += 1
                    log_terminal(f"   ❌ Erro crítico ao mover '{item}': {str(e)}", level="error")

        # Preparar sumário para o arquivo de status
        status_msg = [
            f"Servidor Ativo: {destino_raiz}",
            f"Total de itens movidos: {moved_count}",
            f"Total de erros: {error_count}"
        ]
        if itens_detalhes:
            status_msg.append("Detalhes das movimentações (últimos 10):")
            status_msg.extend(itens_detalhes[-10:])

        update_status_file(status_msg)
        log_terminal(f"VARREDURA CONCLUÍDA | Movidos: {moved_count} | Erros: {error_count}")

    except Exception as e:
        log_terminal(f"Erro inesperado durante a varredura: {e}", level="error")


def interactive_menu():
    """Exibe o menu profissional no terminal."""
    print("\n" + "═"*65)
    print("        SISTEMA DE GUARDA DE ARQUIVOS - LABORATÓRIO")
    print("═"*65)
    print(" [R] Executar Backup Manual")
    print(" [N] Testar Conectividade de Rede")
    print(" [O] Listar Pastas de Origem Identificadas")
    print(" [S] Verificar Localização de Logs")
    print(" [Q] Sair do Sistema")
    print("═"*65)


def main():
    """Ponto de entrada do script."""
    log_terminal("Iniciando serviço GuardaArquivosLab...")
    
    # Thread para o loop automático de backup
    def automatic_loop():
        while True:
            varredura()
            proxima = datetime.now() + timedelta(seconds=CONFIG.INTERVALO_SEGUNDOS)
            log_terminal(f"Aguardando... Próxima varredura automática em {proxima.strftime('%H:%M:%S')}")
            time.sleep(CONFIG.INTERVALO_SEGUNDOS)

    thread_auto = threading.Thread(target=automatic_loop, daemon=True)
    thread_auto.start()

    # Loop da Interface CLI
    while True:
        interactive_menu()
        try:
            opcao = input("\nSelecione uma opção: ").strip().upper()

            if opcao == 'R':
                varredura()
            elif opcao == 'N':
                obter_caminho_ativo()
            elif opcao == 'O':
                get_origens()
            elif opcao == 'S':
                print(f"\n📂 Logs disponíveis em: {CONFIG.PASTA_LOGS}")
            elif opcao == 'Q':
                log_terminal("Encerrando sistema...")
                break
            else:
                print("\n⚠️ Opção inválida. Tente novamente.")
        except KeyboardInterrupt:
            print("\nOperação cancelada pelo usuário. Saindo...")
            break
        except Exception as e:
            log_terminal(f"Erro na interface: {e}", level="error")


if __name__ == "__main__":
    main()
