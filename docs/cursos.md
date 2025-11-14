# 🎵 Nossos Cursos

<div class="grid" style="display: grid; grid-template-columns: 1fr 3fr; gap: 2rem; margin: 2rem 0;">
  <!-- Filtros -->
  <div style="background-color: #f9fafb; padding: 1.5rem; border-radius: 0.5rem; height: fit-content;">
    <h3 style="margin-top: 0; color: #1f2937;">Filtrar Cursos</h3>
    
    <div style="margin-bottom: 1.5rem;">
      <label for="search" style="display: block; margin-bottom: 0.5rem; font-weight: 500;">Buscar</label>
      <input type="text" id="search" placeholder="Digite para buscar..." 
             style="width: 100%; padding: 0.5rem; border: 1px solid #e5e7eb; border-radius: 0.375rem;">
    </div>
    
    <div style="margin-bottom: 1.5rem;">
      <div style="font-weight: 500; margin-bottom: 0.5rem;">Instrumento</div>
      <div style="display: flex; flex-direction: column; gap: 0.5rem;">
        <label style="display: flex; align-items: center; gap: 0.5rem;">
          <input type="checkbox" name="instrument" value="piano" checked>
          Piano
        </label>
        <label style="display: flex; align-items: center; gap: 0.5rem;">
          <input type="checkbox" name="instrument" value="violao" checked>
          Violão
        </label>
        <label style="display: flex; align-items: center; gap: 0.5rem;">
          <input type="checkbox" name="instrument" value="guitarra" checked>
          Guitarra
        </label>
        <label style="display: flex; align-items: center; gap: 0.5rem;">
          <input type="checkbox" name="instrument" value="bateria" checked>
          Bateria
        </label>
        <label style="display: flex; align-items: center; gap: 0.5rem;">
          <input type="checkbox" name="instrument" value="canto" checked>
          Canto
        </label>
        <label style="display: flex; align-items: center; gap: 0.5rem;">
          <input type="checkbox" name="instrument" value="sopro" checked>
          Instrumentos de Sopro
        </label>
      </div>
    </div>
    
    <div>
      <div style="font-weight: 500; margin-bottom: 0.5rem;">Nível</div>
      <div style="display: flex; flex-direction: column; gap: 0.5rem;">
        <label style="display: flex; align-items: center; gap: 0.5rem;">
          <input type="checkbox" name="level" value="iniciante" checked>
          Iniciante
        </label>
        <label style="display: flex; align-items: center; gap: 0.5rem;">
          <input type="checkbox" name="level" value="intermediario" checked>
          Intermediário
        </label>
        <label style="display: flex; align-items: center; gap: 0.5rem;">
          <input type="checkbox" name="level" value="avancado" checked>
          Avançado
        </label>
      </div>
    </div>
  </div>
  
  <!-- Lista de Cursos -->
  <div>
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1.5rem;">
      <h2 style="margin: 0;">Cursos Disponíveis</h2>
      <div style="display: flex; gap: 1rem;">
        <select id="sortBy" style="padding: 0.5rem; border: 1px solid #e5e7eb; border-radius: 0.375rem;">
          <option value="relevance">Relevância</option>
          <option value="price_asc">Preço: menor para maior</option>
          <option value="price_desc">Preço: maior para menor</option>
          <option value="name_asc">Nome (A-Z)</option>
          <option value="name_desc">Nome (Z-A)</option>
        </select>
      </div>
    </div>
    
    <div id="coursesGrid" style="display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 1.5rem;">
      <!-- Cursos serão inseridos aqui via JavaScript -->
    </div>
  </div>
</div>

<!-- Modal de Detalhes do Curso -->
<div id="courseModal" style="display: none; position: fixed; top: 0; left: 0; width: 100%; height: 100%; background-color: rgba(0,0,0,0.5); z-index: 1000; justify-content: center; align-items: center;">
  <div style="background-color: white; width: 90%; max-width: 800px; max-height: 90vh; border-radius: 0.5rem; overflow: auto; position: relative;">
    <button id="closeModal" style="position: absolute; top: 1rem; right: 1rem; background: none; border: none; font-size: 1.5rem; cursor: pointer; color: #6b7280;">&times;</button>
    <div id="modalContent" style="padding: 2rem;">
      <!-- Conteúdo do modal será preenchido via JavaScript -->
    </div>
  </div>
</div>

<script>
// Dados dos cursos (em um cenário real, isso viria de uma API)
const courses = [
  {
    id: 1,
    name: 'Piano Iniciante',
    instrument: 'piano',
    level: 'iniciante',
    price: 299.90,
    duration: '6 meses',
    description: 'Aprenda os fundamentos do piano, leitura de partituras e toque suas primeiras músicas.',
    image: 'https://images.unsplash.com/photo-1571974599782-87624638275e?ixlib=rb-4.0.3&ixid=M3wxMjA3fDB8MHxwaG90by1wYWdlfHx8fGVufDB8fHx8fA%3D%3D&auto=format&fit=crop&w=1000&q=80',
    features: [
      'Aulas individuais de 1 hora',
      'Material didático incluso',
      'Acesso à plataforma online',
      'Avaliação de desempenho'
    ]
  },
  {
    id: 2,
    name: 'Violão Popular',
    instrument: 'violao',
    level: 'intermediario',
    price: 249.90,
    duration: '4 meses',
    description: 'Domine técnicas do violão popular e toque seus artistas favoritos.',
    image: 'https://images.unsplash.com/photo-1511671782779-c97d3d27a5d4?ixlib=rb-4.0.3&ixid=M3wxMjA3fDB8MHxwaG90by1wYWdlfHx8fGVufDB8fHx8fA%3D%3D&auto=format&fit=crop&w=1000&q=80',
    features: [
      'Aulas em grupo (máx. 5 alunos)',
      'Repertório personalizado',
      'Aulas gravadas disponíveis',
      'Certificado ao final'
    ]
  },
  // Adicione mais cursos conforme necessário
  {
    id: 3,
    name: 'Guitarra Elétrica',
    instrument: 'guitarra',
    level: 'avancado',
    price: 349.90,
    duration: '8 meses',
    description: 'Técnicas avançadas de guitarra elétrica para quem quer se destacar.',
    image: 'https://images.unsplash.com/photo-1519225421980-715cb0215aed?ixlib=rb-4.0.3&ixid=M3wxMjA3fDB8MHxwaG90by1wYWdlfHx8fGVufDB8fHx8fA%3D%3D&auto=format&fit=crop&w=1000&q=80',
    features: [
      'Aulas individuais',
      'Técnicas avançadas',
      'Gravação em estúdio',
      'Preparação para palco'
    ]
  },
  {
    id: 4,
    name: 'Bateria para Iniciantes',
    instrument: 'bateria',
    level: 'iniciante',
    price: 279.90,
    duration: '6 meses',
    description: 'Aprenda os primeiros ritmos e desenvolva sua coordenação motora.',
    image: 'https://images.unsplash.com/photo-1519892300165-cb554393a107?ixlib=rb-4.0.3&ixid=M3wxMjA3fDB8MHxwaG90by1wYWdlfHx8fGVufDB8fHx8fA%3D%3D&auto=format&fit=crop&w=1000&q=80',
    features: [
      'Aulas individuais',
      'Rudimentos básicos',
      'Noções de ritmo',
      'Técnicas de baqueta'
    ]
  },
  {
    id: 5,
    name: 'Canto Popular',
    instrument: 'canto',
    level: 'intermediario',
    price: 229.90,
    duration: '4 meses',
    description: 'Desenvolva sua voz e técnica vocal para cantar com confiança.',
    image: 'https://images.unsplash.com/photo-1511671782779-c97d3d27a5d4?ixlib=rb-4.0.3&ixid=M3wxMjA3fDB8MHxwaG90by1wYWdlfHx8fGVufDB8fHx8fA%3D%3D&auto=format&fit=crop&w=1000&q=80',
    features: [
      'Técnica vocal',
      'Respiração diafragmática',
      'Interpretação',
      'Preparação para palco'
    ]
  },
  {
    id: 6,
    name: 'Saxofone',
    instrument: 'sopro',
    level: 'iniciante',
    price: 319.90,
    duration: '6 meses',
    description: 'Aprenda a tocar saxofone com um método prático e eficiente.',
    image: 'https://images.unsplash.com/photo-1579705745813-a459a3129c17?ixlib=rb-4.0.3&ixid=M3wxMjA3fDB8MHxwaG90by1wYWdlfHx8fGVufDB8fHx8fA%3D%3D&auto=format&fit=crop&w=1000&q=80',
    features: [
      'Emissão de som',
      'Escalas e arpejos',
      'Repertório variado',
      'Técnicas de respiração'
    ]
  }
];

// Função para renderizar os cursos
function renderCourses() {
  const coursesGrid = document.getElementById('coursesGrid');
  const searchTerm = document.getElementById('search').value.toLowerCase();
  const selectedInstruments = Array.from(document.querySelectorAll('input[name="instrument"]:checked')).map(cb => cb.value);
  const selectedLevels = Array.from(document.querySelectorAll('input[name="level"]:checked')).map(cb => cb.value);
  const sortBy = document.getElementById('sortBy').value;
  
  // Filtrar cursos
  let filteredCourses = courses.filter(course => {
    const matchesSearch = course.name.toLowerCase().includes(searchTerm) || 
                         course.description.toLowerCase().includes(searchTerm);
    const matchesInstrument = selectedInstruments.includes(course.instrument);
    const matchesLevel = selectedLevels.includes(course.level);
    return matchesSearch && matchesInstrument && matchesLevel;
  });
  
  // Ordenar cursos
  filteredCourses.sort((a, b) => {
    switch(sortBy) {
      case 'price_asc': return a.price - b.price;
      case 'price_desc': return b.price - a.price;
      case 'name_asc': return a.name.localeCompare(b.name);
      case 'name_desc': return b.name.localeCompare(a.name);
      default: return 0; // Relevância (ordem original)
    }
  });
  
  // Renderizar cursos
  coursesGrid.innerHTML = filteredCourses.length > 0 
    ? filteredCourses.map(course => `
        <div class="course-card" style="border: 1px solid #e5e7eb; border-radius: 0.5rem; overflow: hidden; transition: transform 0.2s;">
          <div style="height: 180px; overflow: hidden;">
            <img src="${course.image}" alt="${course.name}" style="width: 100%; height: 100%; object-fit: cover;">
          </div>
          <div style="padding: 1.25rem;">
            <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 0.75rem;">
              <h3 style="margin: 0; color: #1f2937;">${course.name}</h3>
              <span style="background-color: #e0f2fe; color: #0369a1; font-size: 0.875rem; padding: 0.25rem 0.5rem; border-radius: 9999px; text-transform: capitalize;">${course.level}</span>
            </div>
            <p style="color: #4b5563; margin-bottom: 1rem; font-size: 0.9375rem;">${course.description}</p>
            <div style="display: flex; justify-content: space-between; align-items: center; margin-top: auto;">
              <div>
                <div style="font-size: 1.25rem; font-weight: 600; color: #1f2937;">R$ ${course.price.toFixed(2).replace('.', ',')}</div>
                <div style="font-size: 0.875rem; color: #6b7280;">${course.duration}</div>
              </div>
              <button onclick="openCourseModal(${course.id})" style="background-color: #2563eb; color: white; font-weight: 500; padding: 0.5rem 1rem; border: none; border-radius: 0.375rem; cursor: pointer;">
                Saiba Mais
              </button>
            </div>
          </div>
        </div>
      `).join('')
    : '<div style="grid-column: 1 / -1; text-align: center; padding: 2rem; color: #6b7280;">Nenhum curso encontrado com os filtros selecionados.</div>';
}

// Função para abrir o modal com detalhes do curso
function openCourseModal(courseId) {
  const course = courses.find(c => c.id === courseId);
  if (!course) return;
  
  const modal = document.getElementById('courseModal');
  const modalContent = document.getElementById('modalContent');
  
  modalContent.innerHTML = `
    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 2rem;">
      <div>
        <img src="${course.image}" alt="${course.name}" style="width: 100%; border-radius: 0.5rem;">
      </div>
      <div>
        <h2 style="margin-top: 0; color: #1f2937;">${course.name}</h2>
        <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 1.5rem;">
          <span style="background-color: #e0f2fe; color: #0369a1; font-size: 0.875rem; padding: 0.25rem 0.75rem; border-radius: 9999px; text-transform: capitalize;">
            ${course.level}
          </span>
          <span style="color: #6b7280; font-size: 0.875rem;">${course.duration}</span>
        </div>
        
        <div style="margin-bottom: 1.5rem;">
          <h3 style="margin-top: 0; color: #1f2937; font-size: 1.25rem;">Sobre o Curso</h3>
          <p style="color: #4b5563; line-height: 1.6;">${course.description}</p>
        </div>
        
        <div style="margin-bottom: 1.5rem;">
          <h3 style="margin-top: 0; color: #1f2937; font-size: 1.25rem;">O que você vai aprender</h3>
          <ul style="padding-left: 1.25rem; color: #4b5563; line-height: 1.8;">
            ${course.features.map(feature => `<li>${feature}</li>`).join('')}
          </ul>
        </div>
        
        <div style="background-color: #f9fafb; padding: 1.25rem; border-radius: 0.5rem; margin-bottom: 1.5rem;">
          <div style="font-size: 1.5rem; font-weight: 700; color: #1f2937; margin-bottom: 0.5rem;">
            R$ ${course.price.toFixed(2).replace('.', ',')} 
            <span style="font-size: 1rem; font-weight: 400; color: #6b7280;">/mês</span>
          </div>
          <p style="color: #6b7280; margin: 0.5rem 0 1.5rem 0;">${course.duration} de duração</p>
          <button onclick="alert('Matrícula realizada com sucesso! Entraremos em contato em breve.'); closeModal();" 
                  style="width: 100%; background-color: #2563eb; color: white; font-weight: 500; padding: 0.75rem; border: none; border-radius: 0.375rem; cursor: pointer; font-size: 1rem;">
            Quero me matricular
          </button>
        </div>
      </div>
    </div>
  `;
  
  modal.style.display = 'flex';
  document.body.style.overflow = 'hidden';
}

// Função para fechar o modal
function closeModal() {
  const modal = document.getElementById('courseModal');
  modal.style.display = 'none';
  document.body.style.overflow = 'auto';
}

// Event Listeners
document.addEventListener('DOMContentLoaded', () => {
  // Renderizar cursos iniciais
  renderCourses();
  
  // Adicionar event listeners para filtros
  document.getElementById('search').addEventListener('input', renderCourses);
  document.querySelectorAll('input[type="checkbox"]').forEach(checkbox => {
    checkbox.addEventListener('change', renderCourses);
  });
  document.getElementById('sortBy').addEventListener('change', renderCourses);
  
  // Fechar modal ao clicar no botão X ou fora do conteúdo
  document.getElementById('closeModal').addEventListener('click', closeModal);
  document.getElementById('courseModal').addEventListener('click', (e) => {
    if (e.target === document.getElementById('courseModal')) {
      closeModal();
    }
  });
  
  // Fechar modal com a tecla ESC
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      closeModal();
    }
  });
});

// Expor funções para o escopo global
window.openCourseModal = openCourseModal;
window.closeModal = closeModal;
</script>

<style>
/* Estilos para os cards de curso */
.course-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05);
  transition: all 0.2s ease-in-out;
}

/* Animações para o modal */
@keyframes fadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}

@keyframes slideIn {
  from { transform: translateY(20px); opacity: 0; }
  to { transform: translateY(0); opacity: 1; }
}

#courseModal {
  animation: fadeIn 0.3s ease-out;
}

#courseModal > div {
  animation: slideIn 0.3s ease-out;
}

/* Responsividade */
@media (max-width: 1024px) {
  .grid {
    grid-template-columns: 1fr !important;
  }
  
  #courseModal > div {
    width: 95% !important;
    max-height: 90vh !important;
  }
  
  #modalContent > div {
    grid-template-columns: 1fr !important;
  }
}

@media (max-width: 768px) {
  #coursesGrid {
    grid-template-columns: 1fr !important;
  }
}
</style>
