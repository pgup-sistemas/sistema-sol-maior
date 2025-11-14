# Acessos e Perfis Demo - Sistema SolMaior

Este documento contém as informações de acesso para os usuários demo criados pelo sistema de seed do SolMaior.

## 📋 Visão Geral

O sistema possui 5 usuários demo pré-configurados com diferentes perfis e permissões, representando os principais tipos de usuários do sistema.

## 👥 Usuários Demo

### 1. Administrador
**Email:** admin@demo.com
**Nome:** Administrador Demo
**Perfil:** admin
**Senha:** Admin@123456

**Permissões:**
- Acesso total ao sistema (*)
- Gerenciamento completo de todas as funcionalidades
- Controle de usuários, roles e permissões
- Acesso a relatórios administrativos

---

### 2. Secretária
**Email:** secretaria@demo.com
**Nome:** Secretária Demo
**Perfil:** secretary
**Senha:** Secret@123456

**Permissões:**
- Gerenciamento de estudantes (create, read, update, delete)
- Gerenciamento de responsáveis (create, read, update, delete)
- Gerenciamento de contratos (create, view, update)
- Processamento de renovações (send, process)
- Controle de pagamentos (view)
- Geração de recibos
- Gerenciamento de salas
- Controle de calendário

---

### 3. Professor
**Email:** professor@demo.com
**Nome:** Professor Demo
**Perfil:** teacher
**Senha:** Professor@123456

**Permissões:**
- Visualização de estudantes atribuídos (read_assigned)
- Gerenciamento de aulas próprias (read_own, update_own)
- Marcação de presença em aulas próprias (mark_own)
- Criação e avaliação de feedback
- Criação e correção de tarefas (homework)
- Upload e gerenciamento de materiais
- Gerenciamento de disponibilidade própria
- Criação de tickets
- Solicitação de remarcações

---

### 4. Aluno
**Email:** aluno@demo.com
**Nome:** Aluno Demo
**Perfil:** student
**Senha:** Aluno@123456

**Permissões:**
- Visualização do próprio perfil (read_own, update_own)
- Visualização de aulas próprias
- Visualização de presença própria
- Visualização de feedback próprio
- Visualização e submissão de tarefas próprias
- Acesso a materiais das aulas inscritas
- Compra de materiais adicionais
- Criação de tickets próprios
- Confirmação de renovações próprias
- Inscrição em recitais

---

### 5. Responsável
**Email:** responsavel@demo.com
**Nome:** Responsável Demo
**Perfil:** guardian
**Senha:** Responsavel@123456

**Permissões:**
- Visualização de dados do filho (student.read_child)
- Visualização de aulas do filho (lessons.read_child)
- Visualização de presença do filho (attendance.read_child)
- Visualização de feedback do filho (feedback.read_child)
- Visualização de tarefas do filho (homework.read_child)
- Visualização de pagamentos do filho (payments.view_child)
- Pagamento de mensalidades (payments.pay)
- Assinatura de contratos
- Confirmação de renovações
- Criação de tickets para o filho

## 🏫 Dados Demo Criados

### Escola
- **Nome:** Escola de Música Demo
- **Código do Tenant:** demo
- **Slug:** escola-musica-demo
- **Endereço:** Rua Demo, 123 - São Paulo/SP
- **Email:** demo@solmaior.com
- **Telefone:** +55 11 98765-4321

### Estudantes Demo
1. **Ana Silva**
   - CPF: 123.456.789-03
   - Data de nascimento: 15/05/2010
   - Email: ana.silva@example.com
   - Telefone: +55 11 98765-4323
   - Status: Ativo
   - Matrícula: 2024001

2. **Carlos Silva**
   - CPF: 123.456.789-04
   - Data de nascimento: 20/08/2012
   - Email: carlos.silva@example.com
   - Telefone: +55 11 98765-4324
   - Status: Ativo
   - Matrícula: 2024002

### Responsáveis Demo
1. **Maria Silva** (Mãe)
   - CPF: 123.456.789-01
   - Telefone: +55 11 98765-4321
   - Email: maria.silva@example.com
   - Contato de emergência: Sim

2. **João Silva** (Pai)
   - CPF: 123.456.789-02
   - Telefone: +55 11 98765-4322
   - Email: joao.silva@example.com
   - Contato de emergência: Não

## 🔐 Como Acessar o Sistema

1. **Iniciar o servidor:**
   ```bash
   cd backend
   python3 run.py
   ```

2. **Acesso local:** http://127.0.0.1:5000
3. **Acesso na rede:** http://192.168.100.10:5000 (dependendo da configuração de rede)

4. **Login:**
   - Use qualquer um dos emails e senhas listados acima
   - O sistema redirecionará automaticamente para o dashboard apropriado do perfil

## ⚠️ Avisos Importantes

- **Senhas de demonstração:** As senhas listadas são para uso em ambiente de desenvolvimento/teste apenas
- **Dados fictícios:** Todos os dados são fictícios e gerados para demonstração
- **Ambiente de produção:** Nunca use essas credenciais em produção
- **Reset do banco:** Para limpar os dados demo, delete o arquivo `backend/instance/solmaior_dev.db`

## 📞 Suporte

Para dúvidas sobre o sistema ou problemas de acesso, consulte a documentação técnica ou entre em contato com a equipe de desenvolvimento.