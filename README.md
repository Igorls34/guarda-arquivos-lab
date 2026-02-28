# 📁 GuardaArquivosLab

> **Sistema de Backup Automatizado para Laboratórios de Ensino.**

Este projeto foi desenvolvido para automatizar a guarda de arquivos em ambientes de rede escolar, garantindo que os trabalhos dos alunos sejam salvos com segurança em servidores centrais, mesmo que esqueçam de fazê-lo manualmente.

---

## 🚩 O Problema

Em laboratórios de informática escolares, é comum que alunos salvem seus trabalhos localmente no **Desktop** ou em **Documentos**. No entanto, muitos desses computadores possuem sistemas de limpeza automática (como *Deep Freeze* ou restauração de imagem) que apagam todos os dados ao reiniciar. O resultado é a perda recorrente de projetos e trabalhos importantes.

## 💡 A Solução

O **GuardaArquivosLab** é um script Python que roda silenciosamente em segundo plano, monitorando as pastas locais mais utilizadas. Ele utiliza expressões regulares (**RegEx**) para identificar arquivos que contenham a matrícula do aluno no nome, movendo-os automaticamente para a pasta correspondente no servidor de rede da escola.

### Principais Funcionalidades:
- 🕒 **Monitoramento Contínuo:** Varreduras automáticas em intervalos configuráveis.
- 📂 **Organização Inteligente:** Separa os arquivos por Matrícula e Curso no servidor.
- 🔗 **Conectividade Robusta:** Tenta reconectar automaticamente a múltiplos endereços de servidor (IP/UNC).
- 🛡️ **Resolução de Conflitos:** Evita sobrescrever arquivos com nomes iguais usando *timestamps*.
- ☁️ **Suporte ao OneDrive:** Detecta automaticamente pastas sincronizadas pelo OneDrive no Windows.

---

## 🛠️ Tecnologias Utilizadas

- **Python 3.x:** Linguagem base do projeto.
- **Threading:** Para execução do backup em segundo plano sem travar a interface.
- **RegEx (re):** Validação e extração de padrões de matrícula nos nomes dos arquivos.
- **Subprocess:** Integração com comandos de rede do Windows (`net use`).
- **Python-Dotenv:** Gestão segura de credenciais de rede.

---

## 🚀 Instalação e Configuração

### 1. Pré-requisitos
Certifique-se de ter o Python 3 instalado em sua máquina.

### 2. Preparando o Ambiente
Clone o repositório e instale as dependências:
```bash
git clone https://github.com/seu-usuario/guarda-arquivos-lab.git
cd guarda-arquivos-lab
pip install -r requirements.txt
```

### 3. Configurando Credenciais (Segurança)
Renomeie o arquivo `.env.example` para `.env` e insira as credenciais de rede da escola:
```env
REDE_USER=seu_usuario_rede
REDE_PASS=sua_senha_segura
```
*As senhas nunca são expostas no código principal, garantindo a proteção da infraestrutura da escola.*

### 4. Automatizando no Windows
Para que o script inicie automaticamente com o Windows:
1. Pressione `Win + R`, digite `shell:startup` e dê Enter.
2. Crie um atalho para o arquivo `script_guarda_arquivos.pyw` nesta pasta.
3. *Opcional:* Utilize o `install.bat` (se disponível) para automatizar a criação do ambiente virtual e atalhos.

---

## ⚙️ Fluxo de Operação

1. **Inicialização:** O script carrega as configurações do `.env` e inicia uma thread de monitoramento.
2. **Varredura:** A cada 10 minutos, o sistema verifica as pastas *Desktop* e *Documents*.
3. **Identificação:** Se um arquivo contém um padrão de 4 dígitos (ex: 8542), ele é marcado para backup.
4. **Mapeamento:** O script verifica qual servidor de rede está disponível no momento.
5. **Movimentação:** O arquivo é movido com segurança. Se já existir um arquivo com o mesmo nome no destino, ele cria uma cópia numerada.
6. **Logging:** Todas as ações são registradas em `C:\GuardaArquivosLab\logs` para auditoria do suporte técnico.

---

## 📄 Licença

Este projeto está sob a licença MIT. Veja o arquivo [LICENSE](LICENSE) para mais detalhes.

---
*Desenvolvido com foco em automação e facilidade para ambientes educacionais.* 🎓
