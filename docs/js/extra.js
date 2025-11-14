/**
 * Scripts personalizados para o site da SolMaior
 * Inclui funcionalidades como animações, validações de formulário e interatividade
 */

document.addEventListener('DOMContentLoaded', function() {
    // Inicialização de componentes e funcionalidades
    initAnimations();
    initFormValidations();
    initMobileMenu();
    initBackToTop();
    initTooltips();
    initTabs();
    initModals();
    initScrollSpy();
    initLazyLoading();
    initContactForm();
    initCourseFiltering();
    initTestimonialSlider();
    initAOS();
});

/**
 * Inicializa animações de rolagem
 */
function initAnimations() {
    // Verifica se a biblioteca AOS está disponível
    if (typeof AOS !== 'undefined') {
        AOS.init({
            duration: 800,
            easing: 'ease-in-out',
            once: true,
            mirror: false
        });
    }

    // Adiciona classe de animação quando os elementos entram na viewport
    const animateOnScroll = function() {
        const elements = document.querySelectorAll('.animate-on-scroll');
        
        elements.forEach(element => {
            const elementPosition = element.getBoundingClientRect().top;
            const screenPosition = window.innerHeight / 1.3;
            
            if (elementPosition < screenPosition) {
                element.classList.add('animate-fade-in');
            }
        });
    };
    
    window.addEventListener('scroll', animateOnScroll);
    animateOnScroll(); // Executa uma vez no carregamento da página
}

/**
 * Inicializa validações de formulário
 */
function initFormValidations() {
    // Seleciona todos os formulários que precisam de validação
    const forms = document.querySelectorAll('.needs-validation');
    
    // Itera sobre cada formulário
    Array.from(forms).forEach(form => {
        form.addEventListener('submit', event => {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            
            form.classList.add('was-validated');
        }, false);
        
        // Adiciona validação em tempo real para campos de e-mail
        const emailInputs = form.querySelectorAll('input[type="email"]');
        emailInputs.forEach(input => {
            input.addEventListener('input', function() {
                if (input.validity.typeMismatch) {
                    input.setCustomValidity('Por favor, insira um endereço de e-mail válido.');
                } else {
                    input.setCustomValidity('');
                }
            });
        });
        
        // Adiciona máscara para campos de telefone
        const phoneInputs = form.querySelectorAll('input[type="tel"]');
        phoneInputs.forEach(input => {
            input.addEventListener('input', function(e) {
                let value = e.target.value.replace(/\D/g, '');
                value = value.replace(/^(\d{2})(\d)/g, '($1) $2');
                value = value.replace(/(\d)(\d{4})$/, '$1-$2');
                e.target.value = value;
            });
        });
    });
}

/**
 * Inicializa o menu móvel
 */
function initMobileMenu() {
    const menuButton = document.querySelector('.navbar-toggler');
    const menu = document.querySelector('.navbar-collapse');
    
    if (menuButton && menu) {
        menuButton.addEventListener('click', function() {
            menu.classList.toggle('show');
            const isExpanded = menuButton.getAttribute('aria-expanded') === 'true';
            menuButton.setAttribute('aria-expanded', !isExpanded);
            
            // Anima o ícone do botão do menu
            const icon = menuButton.querySelector('i');
            if (icon) {
                if (isExpanded) {
                    icon.classList.remove('fa-times');
                    icon.classList.add('fa-bars');
                } else {
                    icon.classList.remove('fa-bars');
                    icon.classList.add('fa-times');
                }
            }
        });
        
        // Fecha o menu quando um item é clicado
        const navLinks = document.querySelectorAll('.nav-link');
        navLinks.forEach(link => {
            link.addEventListener('click', () => {
                if (menu.classList.contains('show')) {
                    menu.classList.remove('show');
                    menuButton.setAttribute('aria-expanded', 'false');
                    const icon = menuButton.querySelector('i');
                    if (icon) {
                        icon.classList.remove('fa-times');
                        icon.classList.add('fa-bars');
                    }
                }
            });
        });
    }
}

/**
 * Inicializa o botão de voltar ao topo
 */
function initBackToTop() {
    const backToTopButton = document.querySelector('.back-to-top');
    
    if (backToTopButton) {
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
}

/**
 * Inicializa tooltips
 */
function initTooltips() {
    // Verifica se o Bootstrap está disponível
    if (typeof bootstrap !== 'undefined' && bootstrap.Tooltip) {
        const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
        tooltipTriggerList.map(function (tooltipTriggerEl) {
            return new bootstrap.Tooltip(tooltipTriggerEl);
        });
    } else {
        // Fallback para tooltips personalizados se o Bootstrap não estiver disponível
        const tooltips = document.querySelectorAll('[data-tooltip]');
        
        tooltips.forEach(tooltip => {
            tooltip.addEventListener('mouseenter', function() {
                const tooltipText = this.getAttribute('data-tooltip');
                const tooltipElement = document.createElement('div');
                tooltipElement.className = 'custom-tooltip';
                tooltipElement.textContent = tooltipText;
                
                document.body.appendChild(tooltipElement);
                
                const rect = this.getBoundingClientRect();
                tooltipElement.style.top = `${rect.top - tooltipElement.offsetHeight - 10}px`;
                tooltipElement.style.left = `${rect.left + (this.offsetWidth / 2) - (tooltipElement.offsetWidth / 2)}px`;
                tooltipElement.classList.add('show');
                
                this.tooltipElement = tooltipElement;
            });
            
            tooltip.addEventListener('mouseleave', function() {
                if (this.tooltipElement) {
                    this.tooltipElement.remove();
                    this.tooltipElement = null;
                }
            });
        });
    }
}

/**
 * Inicializa abas
 */
function initTabs() {
    const tabLinks = document.querySelectorAll('.tab-button');
    
    tabLinks.forEach(link => {
        link.addEventListener('click', function(e) {
            e.preventDefault();
            
            const tabId = this.getAttribute('data-tab');
            const tabContent = document.getElementById(tabId);
            
            if (tabContent) {
                // Remove a classe ativa de todas as abas e conteúdos
                document.querySelectorAll('.tab-button').forEach(btn => btn.classList.remove('active'));
                document.querySelectorAll('.tab-content').forEach(content => content.classList.remove('active'));
                
                // Adiciona a classe ativa à aba e conteúdo clicados
                this.classList.add('active');
                tabContent.classList.add('active');
                
                // Dispara um evento personalizado para notificar outras partes do código sobre a mudança de aba
                const event = new CustomEvent('tabChanged', { detail: { tabId } });
                document.dispatchEvent(event);
            }
        });
    });
    
    // Ativa a primeira aba por padrão
    if (tabLinks.length > 0) {
        tabLinks[0].click();
    }
}

/**
 * Inicializa modais
 */
function initModals() {
    // Fecha o modal quando o usuário clica fora dele
    const modals = document.querySelectorAll('.modal');
    
    modals.forEach(modal => {
        modal.addEventListener('click', function(e) {
            if (e.target === this) {
                closeModal(this);
            }
        });
        
        // Adiciona botão de fechar
        const closeButtons = modal.querySelectorAll('[data-dismiss="modal"]');
        closeButtons.forEach(button => {
            button.addEventListener('click', () => closeModal(modal));
        });
    });
    
    // Função para abrir um modal por ID
    window.openModal = function(modalId) {
        const modal = document.getElementById(modalId);
        if (modal) {
            modal.style.display = 'flex';
            document.body.style.overflow = 'hidden';
            
            // Dispara um evento personalizado quando o modal é aberto
            const event = new CustomEvent('modalOpened', { detail: { modalId } });
            document.dispatchEvent(event);
        }
    };
    
    // Função para fechar um modal
    window.closeModal = function(modal) {
        if (typeof modal === 'string') {
            modal = document.getElementById(modal);
        }
        
        if (modal) {
            modal.style.display = 'none';
            document.body.style.overflow = 'auto';
            
            // Dispara um evento personalizado quando o modal é fechado
            const event = new CustomEvent('modalClosed', { detail: { modalId: modal.id } });
            document.dispatchEvent(event);
        }
    };
    
    // Fecha o modal com a tecla ESC
    document.addEventListener('keydown', function(e) {
        if (e.key === 'Escape') {
            modals.forEach(modal => {
                if (modal.style.display === 'flex') {
                    closeModal(modal);
                }
            });
        }
    });
}

/**
 * Inicializa o scroll spy para destacar itens do menu de navegação
 */
function initScrollSpy() {
    const sections = document.querySelectorAll('section[id]');
    const navLinks = document.querySelectorAll('.nav-link[href^="#"]');
    
    if (sections.length > 0 && navLinks.length > 0) {
        window.addEventListener('scroll', function() {
            let current = '';
            
            sections.forEach(section => {
                const sectionTop = section.offsetTop;
                const sectionHeight = section.offsetHeight;
                
                if (pageYOffset >= (sectionTop - sectionHeight / 3)) {
                    current = section.getAttribute('id');
                }
            });
            
            navLinks.forEach(link => {
                link.classList.remove('active');
                if (link.getAttribute('href') === `#${current}`) {
                    link.classList.add('active');
                }
            });
        });
    }
}

/**
 * Inicializa o carregamento lazy de imagens
 */
function initLazyLoading() {
    const lazyImages = document.querySelectorAll('img[data-src]');
    
    if ('IntersectionObserver' in window) {
        const imageObserver = new IntersectionObserver((entries, observer) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    const img = entry.target;
                    img.src = img.dataset.src;
                    img.removeAttribute('data-src');
                    img.classList.add('loaded');
                    observer.unobserve(img);
                }
            });
        });
        
        lazyImages.forEach(img => imageObserver.observe(img));
    } else {
        // Fallback para navegadores sem suporte a IntersectionObserver
        const lazyLoad = function() {
            lazyImages.forEach(img => {
                if (img.getBoundingClientRect().top <= window.innerHeight && img.getBoundingClientRect().bottom >= 0) {
                    img.src = img.dataset.src;
                    img.removeAttribute('data-src');
                    img.classList.add('loaded');
                }
            });
            
            // Remove o evento após carregar todas as imagens
            if (document.querySelectorAll('img[data-src]').length === 0) {
                window.removeEventListener('scroll', lazyLoad);
                window.removeEventListener('resize', lazyLoad);
                window.removeEventListener('orientationchange', lazyLoad);
            }
        };
        
        window.addEventListener('scroll', lazyLoad);
        window.addEventListener('resize', lazyLoad);
        window.addEventListener('orientationchange', lazyLoad);
        
        // Executa uma vez no carregamento da página
        lazyLoad();
    }
}

/**
 * Inicializa o formulário de contato
 */
function initContactForm() {
    const contactForm = document.getElementById('contactForm');
    
    if (contactForm) {
        contactForm.addEventListener('submit', function(e) {
            e.preventDefault();
            
            // Simula o envio do formulário
            const formData = new FormData(contactForm);
            const formObject = {};
            
            for (let [key, value] of formData.entries()) {
                formObject[key] = value;
            }
            
            // Aqui você pode adicionar o código para enviar os dados do formulário para o servidor
            console.log('Dados do formulário:', formObject);
            
            // Exibe uma mensagem de sucesso
            const responseDiv = document.getElementById('formResponse');
            if (responseDiv) {
                responseDiv.innerHTML = `
                    <div class="alert alert-success">
                        <i class="fas fa-check-circle"></i>
                        <strong>Mensagem enviada com sucesso!</strong> Entraremos em contato em breve.
                    </div>
                `;
                responseDiv.style.display = 'block';
                contactForm.reset();
                
                // Rola até a mensagem de sucesso
                responseDiv.scrollIntoView({ behavior: 'smooth' });
                
                // Remove a mensagem após 5 segundos
                setTimeout(() => {
                    responseDiv.style.display = 'none';
                }, 5000);
            }
        });
    }
}

/**
 * Inicializa a filtragem de cursos
 */
function initCourseFiltering() {
    const searchInput = document.getElementById('courseSearch');
    const filterButtons = document.querySelectorAll('.course-filter');
    const courseItems = document.querySelectorAll('.course-item');
    
    if (searchInput) {
        searchInput.addEventListener('input', filterCourses);
    }
    
    if (filterButtons.length > 0) {
        filterButtons.forEach(button => {
            button.addEventListener('click', function() {
                // Remove a classe ativa de todos os botões
                filterButtons.forEach(btn => btn.classList.remove('active'));
                // Adiciona a classe ativa ao botão clicado
                this.classList.add('active');
                // Filtra os cursos
                filterCourses();
            });
        });
    }
    
    function filterCourses() {
        const searchTerm = searchInput ? searchInput.value.toLowerCase() : '';
        const activeFilter = document.querySelector('.course-filter.active');
        const filterValue = activeFilter ? activeFilter.getAttribute('data-filter') : 'all';
        
        courseItems.forEach(item => {
            const matchesSearch = item.getAttribute('data-name').toLowerCase().includes(searchTerm) ||
                                 item.getAttribute('data-description').toLowerCase().includes(searchTerm);
            
            const matchesFilter = filterValue === 'all' || 
                                 item.getAttribute('data-category') === filterValue;
            
            if (matchesSearch && matchesFilter) {
                item.style.display = 'block';
                // Adiciona uma animação de fade in
                item.style.animation = 'fadeIn 0.5s ease-in-out';
            } else {
                item.style.display = 'none';
            }
        });
    }
}

/**
 * Inicializa o carrossel de depoimentos
 */
function initTestimonialSlider() {
    const testimonialContainer = document.querySelector('.testimonial-slider');
    
    if (testimonialContainer) {
        // Verifica se o Slick Carousel está disponível
        if (typeof $ !== 'undefined' && $.fn.slick) {
            $(testimonialContainer).slick({
                dots: true,
                infinite: true,
                speed: 500,
                slidesToShow: 1,
                adaptiveHeight: true,
                autoplay: true,
                autoplaySpeed: 5000,
                prevArrow: '<button type="button" class="slick-prev"><i class="fas fa-chevron-left"></i></button>',
                nextArrow: '<button type="button" class="slick-next"><i class="fas fa-chevron-right"></i></button>',
                responsive: [
                    {
                        breakpoint: 768,
                        settings: {
                            arrows: false
                        }
                    }
                ]
            });
        } else {
            // Fallback para navegadores sem Slick Carousel
            const testimonials = document.querySelectorAll('.testimonial-item');
            let currentIndex = 0;
            
            function showTestimonial(index) {
                testimonials.forEach((testimonial, i) => {
                    testimonial.style.display = i === index ? 'block' : 'none';
                });
            }
            
            // Mostra o primeiro depoimento
            showTestimonial(currentIndex);
            
            // Adiciona navegação manual
            const prevButton = document.createElement('button');
            prevButton.className = 'testimonial-nav prev';
            prevButton.innerHTML = '<i class="fas fa-chevron-left"></i>';
            prevButton.addEventListener('click', () => {
                currentIndex = (currentIndex > 0) ? currentIndex - 1 : testimonials.length - 1;
                showTestimonial(currentIndex);
            });
            
            const nextButton = document.createElement('button');
            nextButton.className = 'testimonial-nav next';
            nextButton.innerHTML = '<i class="fas fa-chevron-right"></i>';
            nextButton.addEventListener('click', () => {
                currentIndex = (currentIndex < testimonials.length - 1) ? currentIndex + 1 : 0;
                showTestimonial(currentIndex);
            });
            
            testimonialContainer.appendChild(prevButton);
            testimonialContainer.appendChild(nextButton);
            
            // Troca automática de depoimentos a cada 5 segundos
            setInterval(() => {
                currentIndex = (currentIndex < testimonials.length - 1) ? currentIndex + 1 : 0;
                showTestimonial(currentIndex);
            }, 5000);
        }
    }
}

/**
 * Inicializa a biblioteca AOS (Animate On Scroll)
 */
function initAOS() {
    // Verifica se a biblioteca AOS está disponível
    if (typeof AOS !== 'undefined') {
        AOS.init({
            duration: 800,
            easing: 'ease-in-out',
            once: true,
            mirror: false
        });
        
        // Atualiza AOS quando o DOM for alterado (útil para conteúdo carregado via AJAX)
        document.addEventListener('DOMContentLoaded', AOS.refresh);
        
        // Atualiza AOS quando a janela for redimensionada
        let resizeTimer;
        window.addEventListener('resize', () => {
            clearTimeout(resizeTimer);
            resizeTimer = setTimeout(() => {
                AOS.refresh();
            }, 250);
        });
    }
}

/**
 * Função utilitária para fazer requisições AJAX
 * @param {string} url - URL da requisição
 * @param {string} method - Método HTTP (GET, POST, PUT, DELETE, etc.)
 * @param {Object} data - Dados a serem enviados (opcional)
 * @param {Object} headers - Cabeçalhos personalizados (opcional)
 * @returns {Promise} - Promessa com a resposta da requisição
 */
function ajaxRequest(url, method = 'GET', data = null, headers = {}) {
    return new Promise((resolve, reject) => {
        const xhr = new XMLHttpRequest();
        
        xhr.open(method, url, true);
        
        // Define os cabeçalhos
        xhr.setRequestHeader('Content-Type', 'application/json');
        for (const [key, value] of Object.entries(headers)) {
            xhr.setRequestHeader(key, value);
        }
        
        xhr.onload = function() {
            if (xhr.status >= 200 && xhr.status < 300) {
                try {
                    const response = JSON.parse(xhr.responseText);
                    resolve(response);
                } catch (e) {
                    resolve(xhr.responseText);
                }
            } else {
                reject({
                    status: xhr.status,
                    statusText: xhr.statusText,
                    response: xhr.responseText
                });
            }
        };
        
        xhr.onerror = function() {
            reject({
                status: xhr.status,
                statusText: xhr.statusText,
                response: xhr.responseText
            });
        };
        
        // Envia a requisição com os dados apropriados
        if (data && (method === 'POST' || method === 'PUT' || method === 'PATCH')) {
            xhr.send(JSON.stringify(data));
        } else {
            xhr.send();
        }
    });
}

/**
 * Função utilitária para formatar datas
 * @param {Date|string|number} date - Data a ser formatada
 * @param {string} format - Formato da data (ex: 'dd/MM/yyyy', 'MM/dd/yyyy', 'yyyy-MM-dd', etc.)
 * @returns {string} - Data formatada
 */
function formatDate(date, format = 'dd/MM/yyyy') {
    if (!(date instanceof Date)) {
        date = new Date(date);
    }
    
    // Verifica se a data é válida
    if (isNaN(date.getTime())) {
        return 'Data inválida';
    }
    
    const day = String(date.getDate()).padStart(2, '0');
    const month = String(date.getMonth() + 1).padStart(2, '0');
    const year = date.getFullYear();
    const hours = String(date.getHours()).padStart(2, '0');
    const minutes = String(date.getMinutes()).padStart(2, '0');
    const seconds = String(date.getSeconds()).padStart(2, '0');
    
    // Substitui os placeholders pelos valores da data
    return format
        .replace('dd', day)
        .replace('MM', month)
        .replace('yyyy', year)
        .replace('HH', hours)
        .replace('mm', minutes)
        .replace('ss', seconds);
}

/**
 * Função para exibir notificações na interface
 * @param {string} message - Mensagem a ser exibida
 * @param {string} type - Tipo de notificação (success, error, warning, info)
 * @param {number} duration - Duração em milissegundos (opcional, padrão: 5000)
 */
function showNotification(message, type = 'info', duration = 5000) {
    const notification = document.createElement('div');
    notification.className = `notification ${type}`;
    notification.textContent = message;
    
    // Adiciona a notificação ao corpo do documento
    document.body.appendChild(notification);
    
    // Adiciona a classe para animar a entrada
    setTimeout(() => {
        notification.classList.add('show');
    }, 10);
    
    // Remove a notificação após a duração especificada
    setTimeout(() => {
        notification.classList.remove('show');
        
        // Remove o elemento do DOM após a animação de saída
        setTimeout(() => {
            notification.remove();
        }, 300);
    }, duration);
}

// Adiciona os estilos para as notificações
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

// Adiciona os estilos para animações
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

// Adiciona os estilos para o botão de voltar ao topo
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

// Adiciona o botão de voltar ao topo ao final do corpo
const backToTopButton = document.createElement('button');
backToTopButton.className = 'back-to-top';
backToTopButton.setAttribute('aria-label', 'Voltar ao topo');
backToTopButton.innerHTML = '&uarr;';
document.body.appendChild(backToTopButton);

// Inicializa o botão de voltar ao topo
initBackToTop();
