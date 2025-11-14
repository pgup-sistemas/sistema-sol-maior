/**
 * Arquivo principal de inicialização do JavaScript
 * Carrega e inicializa todos os componentes necessários
 */

// Verifica se o DOM foi totalmente carregado
document.addEventListener('DOMContentLoaded', function() {
    console.log('DOM totalmente carregado. Inicializando componentes...');
    
    // Carrega os estilos dinâmicos
    loadDynamicStyles();
    
    // Inicializa os componentes
    initializeComponents();
    
    // Carrega dados iniciais se necessário
    loadInitialData();
});

/**
 * Carrega estilos dinâmicos adicionais
 */
function loadDynamicStyles() {
    // Adiciona estilos para o botão de voltar ao topo
    const backToTopStyles = document.createElement('style');
    backToTopStyles.textContent = `
        .back-to-top {
            position: fixed;
            bottom: 20px;
            right: 20px;
            width: 40px;
            height: 40px;
            background-color: #2563eb;
            color: white;
            border: none;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 20px;
            cursor: pointer;
            opacity: 0;
            visibility: hidden;
            transition: all 0.3s ease-in-out;
            z-index: 999;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
        }
        
        .back-to-top:hover {
            background-color: #1d4ed8;
            transform: translateY(-3px);
        }
        
        .back-to-top.show {
            opacity: 1;
            visibility: visible;
        }
    `;
    document.head.appendChild(backToTopStyles);
    
    // Adiciona estilos para notificações
    const notificationStyles = document.createElement('style');
    notificationStyles.textContent = `
        .notification {
            position: fixed;
            top: 20px;
            right: 20px;
            padding: 12px 20px;
            border-radius: 4px;
            color: white;
            font-weight: 500;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
            transform: translateX(120%);
            transition: transform 0.3s ease-in-out;
            z-index: 9999;
            max-width: 320px;
        }
        
        .notification.show {
            transform: translateX(0);
        }
        
        .notification.success {
            background-color: #10b981;
        }
        
        .notification.error {
            background-color: #ef4444;
        }
        
        .notification.warning {
            background-color: #f59e0b;
            color: #1f2937;
        }
        
        .notification.info {
            background-color: #3b82f6;
        }
    `;
    document.head.appendChild(notificationStyles);
    
    // Adiciona estilos para animações
    const animationStyles = document.createElement('style');
    animationStyles.textContent = `
        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(10px); }
            to { opacity: 1; transform: translateY(0); }
        }
        
        .animate-fade-in {
            animation: fadeIn 0.5s ease-out forwards;
        }
        
        @keyframes slideInLeft {
            from { opacity: 0; transform: translateX(-20px); }
            to { opacity: 1; transform: translateX(0); }
        }
        
        .animate-slide-in-left {
            animation: slideInLeft 0.5s ease-out forwards;
        }
        
        @keyframes slideInRight {
            from { opacity: 0; transform: translateX(20px); }
            to { opacity: 1; transform: translateX(0); }
        }
        
        .animate-slide-in-right {
            animation: slideInRight 0.5s ease-out forwards;
        }
    `;
    document.head.appendChild(animationStyles);
}

/**
 * Inicializa os componentes da página
 */
function initializeComponents() {
    // Adiciona o botão de voltar ao topo
    addBackToTopButton();
    
    // Inicializa o menu móvel
    initMobileMenu();
    
    // Inicializa os tooltips
    initTooltips();
    
    // Inicializa os modais
    initModals();
    
    // Inicializa as abas
    initTabs();
    
    // Inicializa o formulário de contato
    if (document.getElementById('contactForm')) {
        initContactForm();
    }
    
    // Inicializa a filtragem de cursos
    if (document.querySelector('.course-item')) {
        initCourseFiltering();
    }
    
    // Inicializa o carrossel de depoimentos
    if (document.querySelector('.testimonial-slider')) {
        initTestimonialSlider();
    }
    
    // Inicializa o scroll spy
    initScrollSpy();
    
    // Inicializa o carregamento lazy de imagens
    initLazyLoading();
    
    // Inicializa animações
    initAnimations();
}

/**
 * Carrega dados iniciais da aplicação
 */
function loadInitialData() {
    // Aqui você pode adicionar chamadas para carregar dados iniciais
    // como listas de cursos, professores, eventos, etc.
    
    // Exemplo: Carrega os cursos mais recentes
    if (document.querySelector('.recent-courses')) {
        // loadRecentCourses();
    }
    
    // Exemplo: Carrega os próximos eventos
    if (document.querySelector('.upcoming-events')) {
        // loadUpcomingEvents();
    }
}

/**
 * Adiciona o botão de voltar ao topo
 */
function addBackToTopButton() {
    // Verifica se o botão já existe
    if (document.querySelector('.back-to-top')) {
        return;
    }
    
    const backToTopButton = document.createElement('button');
    backToTopButton.className = 'back-to-top';
    backToTopButton.setAttribute('aria-label', 'Voltar ao topo');
    backToTopButton.innerHTML = '&uarr;';
    document.body.appendChild(backToTopButton);
    
    // Mostra/oculta o botão com base na posição de rolagem
    window.addEventListener('scroll', function() {
        if (window.pageYOffset > 300) {
            backToTopButton.classList.add('show');
        } else {
            backToTopButton.classList.remove('show');
        }
    });
    
    // Rola suavemente para o topo quando o botão é clicado
    backToTopButton.addEventListener('click', function(e) {
        e.preventDefault();
        window.scrollTo({
            top: 0,
            behavior: 'smooth'
        });
    });
}

// Exporta funções para uso global (se necessário)
window.SolMaior = window.SolMaior || {};
window.SolMaior.init = initializeComponents;
window.SolMaior.showNotification = showNotification;

// Inicializa os componentes quando o DOM estiver pronto
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initializeComponents);
} else {
    initializeComponents();
}
