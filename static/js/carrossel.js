function inicializarCarrossel() {
    const slides = document.querySelectorAll('.slide');
    const indicators = document.querySelectorAll('.indicator');
    let currentSlide = 0;
    
    function mostrarSlide(index) {
        slides.forEach((slide, i) => {
            slide.classList.toggle('active', i === index);
        });
        
        indicators.forEach((indicator, i) => {
            indicator.classList.toggle('active', i === index);
        });
    }
    
    function proximoSlide() {
        currentSlide = (currentSlide + 1) % slides.length;
        mostrarSlide(currentSlide);
    }
    
    // Auto-play
    setInterval(proximoSlide, 4000);
    
    // Indicadores clicáveis
    indicators.forEach((indicator, index) => {
        indicator.addEventListener('click', () => {
            currentSlide = index;
            mostrarSlide(currentSlide);
        });
    });
}

// Chame a função somente depois que o DOM estiver carregado
document.addEventListener('DOMContentLoaded', inicializarCarrossel);