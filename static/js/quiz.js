// EduNexus Interactive Quiz Engine

document.addEventListener('DOMContentLoaded', () => {
    const quizForm = document.getElementById('quizForm');
    if (!quizForm) return;

    const questionBlocks = document.querySelectorAll('.question-block');
    const prevBtn = document.getElementById('prevBtn');
    const nextBtn = document.getElementById('nextBtn');
    const submitBtn = document.getElementById('submitBtn');
    const quizProgress = document.getElementById('quizProgress');
    
    let currentIndex = 0;
    const totalQuestions = questionBlocks.length;

    function updateView() {
        questionBlocks.forEach((block, idx) => {
            block.style.display = (idx === currentIndex) ? 'block' : 'none';
        });

        if (prevBtn) prevBtn.style.display = (currentIndex === 0) ? 'none' : 'inline-flex';
        if (nextBtn) nextBtn.style.display = (currentIndex === totalQuestions - 1) ? 'none' : 'inline-flex';
        if (submitBtn) submitBtn.style.display = (currentIndex === totalQuestions - 1) ? 'inline-flex' : 'none';

        if (quizProgress) {
            const pct = Math.round(((currentIndex + 1) / totalQuestions) * 100);
            quizProgress.style.width = `${pct}%`;
        }
    }

    if (prevBtn) {
        prevBtn.addEventListener('click', () => {
            if (currentIndex > 0) {
                currentIndex--;
                updateView();
            }
        });
    }

    if (nextBtn) {
        nextBtn.addEventListener('click', () => {
            if (currentIndex < totalQuestions - 1) {
                currentIndex++;
                updateView();
            }
        });
    }

    updateView();
});
