# 📞 Fale Conosco

<div class="grid" style="display: grid; grid-template-columns: 1fr 1fr; gap: 2rem; margin: 2rem 0;">
  <div>
    <h2>Envie sua mensagem</h2>
    
    <form id="contactForm" onsubmit="submitForm(event)">
      <div style="margin-bottom: 1rem;">
        <label for="name" style="display: block; margin-bottom: 0.5rem; font-weight: 500;">Nome Completo *</label>
        <input type="text" id="name" name="name" required 
               style="width: 100%; padding: 0.75rem; border: 1px solid #e5e7eb; border-radius: 0.375rem;">
      </div>
      
      <div style="margin-bottom: 1rem;">
        <label for="email" style="display: block; margin-bottom: 0.5rem; font-weight: 500;">E-mail *</label>
        <input type="email" id="email" name="email" required
               style="width: 100%; padding: 0.75rem; border: 1px solid #e5e7eb; border-radius: 0.375rem;">
      </div>
      
      <div style="margin-bottom: 1rem;">
        <label for="subject" style="display: block; margin-bottom: 0.5rem; font-weight: 500;">Assunto *</label>
        <select id="subject" name="subject" required
                style="width: 100%; padding: 0.75rem; border: 1px solid #e5e7eb; border-radius: 0.375rem;">
          <option value="">Selecione um assunto</option>
          <option value="Dúvidas">Dúvidas</option>
          <option value="Sugestões">Sugestões</option>
          <option value="Parcerias">Parcerias</option>
          <option value="Outros">Outros</option>
        </select>
      </div>
      
      <div style="margin-bottom: 1.5rem;">
        <label for="message" style="display: block; margin-bottom: 0.5rem; font-weight: 500;">Mensagem *</label>
        <textarea id="message" name="message" rows="5" required
                  style="width: 100%; padding: 0.75rem; border: 1px solid #e5e7eb; border-radius: 0.375rem;"></textarea>
      </div>
      
      <button type="submit" 
              style="background-color: #2563eb; color: white; font-weight: 500; padding: 0.75rem 1.5rem; 
                     border: none; border-radius: 0.375rem; cursor: pointer; width: 100%;">
        Enviar Mensagem
      </button>
    </form>
    
    <div id="formResponse" style="margin-top: 1rem; padding: 1rem; border-radius: 0.375rem; display: none;"></div>
  </div>
  
  <div>
    <h2>Informações de Contato</h2>
    <div style="margin-top: 2rem;">
      <h3>📧 E-mail</h3>
      <p>contato@solmaior.com.br</p>
      
      <h3 style="margin-top: 1.5rem;">📞 Telefone</h3>
      <p>(11) 99999-9999</p>
      
      <h3 style="margin-top: 1.5rem;">📍 Endereço</h3>
      <p>Rua das Partituras, 123<br>São Paulo - SP<br>CEP: 01234-567</p>
      
      <h3 style="margin-top: 1.5rem;">🕒 Horário de Atendimento</h3>
      <p>Segunda a Sexta: 9h às 18h<br>Sábado: 9h às 12h</p>
    </div>
  </div>
</div>

<script>
// Função para enviar o formulário
function submitForm(event) {
  event.preventDefault();
  
  // Simulação de envio do formulário
  const form = document.getElementById('contactForm');
  const responseDiv = document.getElementById('formResponse');
  
  // Mostrar mensagem de sucesso
  responseDiv.style.display = 'block';
  responseDiv.style.backgroundColor = '#d1fae5';
  responseDiv.style.color = '#065f46';
  responseDiv.innerHTML = '✅ Mensagem enviada com sucesso! Entraremos em contato em breve.';
  
  // Limpar o formulário
  form.reset();
  
  // Aqui você pode adicionar o código para enviar os dados para o backend
  // Exemplo com fetch:
  /*
  const formData = new FormData(form);
  
  fetch('https://api.solmaior.com.br/contact', {
    method: 'POST',
    body: formData
  })
  .then(response => response.json())
  .then(data => {
    responseDiv.style.display = 'block';
    if (data.success) {
      responseDiv.style.backgroundColor = '#d1fae5';
      responseDiv.style.color = '#065f46';
      responseDiv.textContent = '✅ ' + data.message;
      form.reset();
    } else {
      responseDiv.style.backgroundColor = '#fee2e2';
      responseDiv.style.color = '#991b1b';
      responseDiv.textContent = '❌ ' + (data.message || 'Erro ao enviar mensagem. Tente novamente.');
    }
  })
  .catch(error => {
    console.error('Error:', error);
    responseDiv.style.display = 'block';
    responseDiv.style.backgroundColor = '#fee2e2';
    responseDiv.style.color = '#991b1b';
    responseDiv.textContent = '❌ Erro ao enviar mensagem. Tente novamente mais tarde.';
  });
  */
}
</script>

## 📍 Como Chegar

<iframe 
  src="https://www.google.com/maps/embed?pb=!1m18!1m12!1m3!1d3657.0754267452937!2d-46.653426584407744!3d-23.56573436763881!2m3!1f0!2f0!3f0!3m2!1i1024!2i768!4f13.1!3m3!1m2!1s0x94ce59c8da0aa315%3A0xd59f9431f2c9776a!2sAv.%20Paulista%2C%20S%C3%A3o%20Paulo%20-%20SP!5e0!3m2!1spt-BR!2sbr!4v1620000000000!5m2!1spt-BR!2sbr" 
  width="100%" 
  height="450" 
  style="border:0;" 
  allowfullscreen="" 
  loading="lazy">
</iframe>
