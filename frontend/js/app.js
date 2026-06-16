// Configuration
const API_BASE = '/api';

// State
let token = localStorage.getItem('studytime_token');

// DOM Elements
const authView = document.getElementById('auth-view');
const mainLayout = document.getElementById('main-layout');

// Sub-views
const views = {
    dashboard: document.getElementById('dashboard-view'),
    quizzes: document.getElementById('quizzes-view'),
    flashcards: document.getElementById('flashcards-view'),
    'quiz-take': document.getElementById('quiz-take-view'),
    'flashcard-study': document.getElementById('flashcard-study-view')
};

// Auth elements
const loginSection = document.getElementById('login-section');
const registerSection = document.getElementById('register-section');
const loginForm = document.getElementById('login-form');
const registerForm = document.getElementById('register-form');
const logoutBtn = document.getElementById('logout-btn');
const showRegisterBtn = document.getElementById('show-register');
const showLoginBtn = document.getElementById('show-login');

// Nav elements
const navLinks = document.querySelectorAll('.nav-link');
const dashBtnQuizzes = document.getElementById('dash-btn-quizzes');
const dashBtnFlashcards = document.getElementById('dash-btn-flashcards');

// Modal Elements
const modalOverlay = document.getElementById('modal-overlay');
const quizModal = document.getElementById('quiz-modal');
const fcModal = document.getElementById('flashcards-modal');
const createQuizBtn = document.getElementById('create-quiz-btn');
const createFcBtn = document.getElementById('create-flashcards-btn');
const closeModalBtns = document.querySelectorAll('.close-modal-btn');

const generateQuizForm = document.getElementById('generate-quiz-form');
const generateFcForm = document.getElementById('generate-flashcards-form');
const quizLoading = document.getElementById('quiz-loading');
const fcLoading = document.getElementById('fc-loading');

// Initialization
function init() {
    if (token) {
        showView('dashboard');
    } else {
        showView('auth');
    }
}

// Navigation
function showView(viewName) {
    if (viewName === 'auth') {
        mainLayout.classList.remove('active-view');
        authView.classList.add('active-view');
        return;
    }

    // Otherwise, we are in the main layout
    authView.classList.remove('active-view');
    mainLayout.classList.add('active-view');

    // Toggle sub-views
    Object.keys(views).forEach(v => {
        if (v === viewName) {
            views[v].style.display = 'block';
        } else {
            views[v].style.display = 'none';
        }
    });

    // Update nav links
    navLinks.forEach(link => {
        if (link.dataset.target === viewName) {
            link.classList.add('active');
        } else {
            link.classList.remove('active');
        }
    });

    // Fetch data based on view
    if (viewName === 'dashboard') fetchDashboardStats();
    if (viewName === 'quizzes') fetchQuizzes();
    if (viewName === 'flashcards') fetchFlashcards();
}

// Tab Listeners
navLinks.forEach(link => {
    link.addEventListener('click', (e) => {
        e.preventDefault();
        showView(link.dataset.target);
    });
});

if (dashBtnQuizzes) {
    dashBtnQuizzes.addEventListener('click', () => showView('quizzes'));
}
if (dashBtnFlashcards) {
    dashBtnFlashcards.addEventListener('click', () => showView('flashcards'));
}

// Event Listeners
showRegisterBtn.addEventListener('click', (e) => {
    e.preventDefault();
    loginSection.style.display = 'none';
    registerSection.style.display = 'block';
});

showLoginBtn.addEventListener('click', (e) => {
    e.preventDefault();
    registerSection.style.display = 'none';
    loginSection.style.display = 'block';
});

loginForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const email = document.getElementById('login-email').value;
    const password = document.getElementById('login-password').value;
    const btn = loginForm.querySelector('button');
    const originalText = btn.textContent;
    btn.textContent = 'Logging in...';
    btn.disabled = true;

    try {
        const response = await fetch(`${API_BASE}/auth/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            token = data.token;
            localStorage.setItem('studytime_token', token);
            showToast('Logged in successfully', 'success');
            showView('dashboard');
            fetchDashboardStats();
        } else {
            showToast(data.message || data.detail || 'Login failed', 'error');
        }
    } catch (err) {
        showToast('Network error', 'error');
    } finally {
        btn.textContent = originalText;
        btn.disabled = false;
    }
});

registerForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const name = document.getElementById('reg-name').value;
    const email = document.getElementById('reg-email').value;
    const password = document.getElementById('reg-password').value;
    const btn = registerForm.querySelector('button');
    const originalText = btn.textContent;
    btn.textContent = 'Registering...';
    btn.disabled = true;

    try {
        const response = await fetch(`${API_BASE}/auth/register`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name, email, password })
        });
        
        if (response.ok) {
            showToast('Registration successful! Please log in.', 'success');
            registerSection.style.display = 'none';
            loginSection.style.display = 'block';
            document.getElementById('login-email').value = email;
            document.getElementById('login-password').focus();
        } else {
            const data = await response.json();
            const errorMsg = data.errors?.email?.[0] || data.email?.[0] || data.name?.[0] || data.message || data.detail || 'Registration failed';
            showToast(errorMsg, 'error');
        }
    } catch (err) {
        showToast('Network error', 'error');
    } finally {
        btn.textContent = originalText;
        btn.disabled = false;
    }
});

logoutBtn.addEventListener('click', () => {
    token = null;
    localStorage.removeItem('studytime_token');
    showView('auth');
});

// API Calls
async function fetchDashboardStats() {
    const statsContainer = document.getElementById('stats-container');
    
    try {
        const response = await fetch(`${API_BASE}/dashboard/stats`, {
            headers: { 'Authorization': `Bearer ${token}` }
        });
        
        if (response.status === 401 || response.status === 403) {
            logoutBtn.click();
            showToast('Session expired, please login again', 'error');
            return;
        }

        const data = await response.json();
        
        if (response.ok) {
            statsContainer.innerHTML = '';
            
            // Expected backend fields: total_quizzes, total_attempts, average_score
            const stats = [
                { label: 'Total Quizzes', value: data.total_quizzes !== undefined ? data.total_quizzes : '--' },
                { label: 'Total Attempts', value: data.total_attempts !== undefined ? data.total_attempts : '--' },
                { label: 'Average Score', value: data.average_score !== undefined ? `${parseFloat(data.average_score).toFixed(1)}%` : '--%' }
            ];

            stats.forEach(stat => {
                const card = document.createElement('div');
                card.className = 'stat-card glass-panel';
                card.innerHTML = `
                    <div class="stat-value">${stat.value}</div>
                    <div class="stat-label">${stat.label}</div>
                `;
                statsContainer.appendChild(card);
            });
        } else {
             throw new Error("Failed to load");
        }
    } catch (err) {
        showToast('Failed to load dashboard data', 'error');
        statsContainer.innerHTML = `
            <div class="stat-card glass-panel">
                <div class="stat-value">--</div>
                <div class="stat-label">Total Quizzes</div>
            </div>
            <div class="stat-card glass-panel">
                <div class="stat-value">--</div>
                <div class="stat-label">Total Attempts</div>
            </div>
            <div class="stat-card glass-panel">
                <div class="stat-value">--</div>
                <div class="stat-label">Average Score</div>
            </div>
        `;
    }
}

async function fetchQuizzes() {
    const container = document.getElementById('quizzes-container');
    container.innerHTML = '<div class="empty-state glass-panel">Loading quizzes...</div>';
    
    try {
        const response = await fetch(`${API_BASE}/quizzes`, {
            headers: { 'Authorization': `Bearer ${token}` }
        });
        
        if (response.status === 401 || response.status === 403) {
            logoutBtn.click();
            return;
        }

        const data = await response.json();
        
        if (response.ok) {
            if (data.quizzes && data.quizzes.length > 0) {
                container.innerHTML = '';
                data.quizzes.forEach(quiz => {
                    const card = document.createElement('div');
                    card.className = 'list-card glass-panel';
                    card.innerHTML = `
                        <h3>${quiz.title}</h3>
                        <p>${quiz.topic || 'No topic specified'}</p>
                        <div class="meta">
                            <span>${quiz.total_questions || 0} Questions</span>
                            <span>Points: ${quiz.total_points || 0}</span>
                        </div>
                        <button class="btn btn-primary mt-1" onclick="startQuiz('${quiz.id}')">Take Quiz</button>
                    `;
                    container.appendChild(card);
                });
            } else {
                container.innerHTML = '<div class="empty-state glass-panel">You haven\'t created any quizzes yet.</div>';
            }
        } else {
             throw new Error("Failed to load");
        }
    } catch (err) {
        showToast('Failed to load quizzes', 'error');
        container.innerHTML = '<div class="empty-state glass-panel">Error loading quizzes.</div>';
    }
}

async function fetchFlashcards() {
    const container = document.getElementById('flashcards-container');
    container.innerHTML = '<div class="empty-state glass-panel">Loading flashcards...</div>';
    
    try {
        const response = await fetch(`${API_BASE}/flashcard-sets`, {
            headers: { 'Authorization': `Bearer ${token}` }
        });
        
        if (response.status === 401 || response.status === 403) {
            logoutBtn.click();
            return;
        }

        const data = await response.json();
        
        if (response.ok) {
            if (data.flashcard_sets && data.flashcard_sets.length > 0) {
                container.innerHTML = '';
                data.flashcard_sets.forEach(set => {
                    const card = document.createElement('div');
                    card.className = 'list-card glass-panel';
                    card.innerHTML = `
                        <h3>${set.title}</h3>
                        <p>${set.topic || 'No topic specified'}</p>
                        <div class="meta">
                            <span>${set.card_count || 0} Cards</span>
                        </div>
                        <button class="btn btn-primary mt-1" onclick="studyFlashcards('${set.id}')">Study</button>
                    `;
                    container.appendChild(card);
                });
            } else {
                container.innerHTML = '<div class="empty-state glass-panel">You haven\'t created any flashcard sets yet.</div>';
            }
        } else {
             throw new Error("Failed to load");
        }
    } catch (err) {
        showToast('Failed to load flashcard sets', 'error');
        container.innerHTML = '<div class="empty-state glass-panel">Error loading flashcard sets.</div>';
    }
}

// Modals & Generation
function openModal(modalEl) {
    modalOverlay.style.display = 'flex';
    quizModal.style.display = 'none';
    fcModal.style.display = 'none';
    modalEl.style.display = 'block';
}

function closeModal() {
    modalOverlay.style.display = 'none';
    generateQuizForm.reset();
    generateFcForm.reset();
    generateQuizForm.style.display = 'block';
    quizLoading.style.display = 'none';
    generateFcForm.style.display = 'block';
    fcLoading.style.display = 'none';
}

if (createQuizBtn) createQuizBtn.addEventListener('click', () => openModal(quizModal));
if (createFcBtn) createFcBtn.addEventListener('click', () => openModal(fcModal));
closeModalBtns.forEach(btn => btn.addEventListener('click', (e) => {
    e.preventDefault();
    closeModal();
}));

generateQuizForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const title = document.getElementById('quiz-title').value;
    const count = document.getElementById('quiz-count').value;
    const docInput = document.getElementById('quiz-document');
    
    if (!docInput.files.length) {
        showToast('Please select a document', 'error');
        return;
    }

    // Prepare FormData
    const formData = new FormData();
    formData.append('title', title);
    formData.append('total_questions', count);
    formData.append('document', docInput.files[0]);
    // The backend requires sections
    formData.append('sections', JSON.stringify([{ count: count, type: 'multiple_choice' }]));

    generateQuizForm.style.display = 'none';
    quizLoading.style.display = 'flex';

    try {
        const response = await fetch(`${API_BASE}/quizzes/generate`, {
            method: 'POST',
            headers: { 'Authorization': `Bearer ${token}` },
            body: formData
        });

        if (response.status === 401 || response.status === 403) {
            closeModal();
            logoutBtn.click();
            return;
        }

        const data = await response.json();
        if (response.ok) {
            showToast('Quiz generated successfully!', 'success');
            closeModal();
            fetchQuizzes();
        } else {
            const errorMsg = data.errors?.document?.[0] || data.errors?.sections?.[0] || data.message || 'Generation failed';
            showToast(errorMsg, 'error');
            generateQuizForm.style.display = 'block';
            quizLoading.style.display = 'none';
        }
    } catch (err) {
        showToast('Network error during generation', 'error');
        generateQuizForm.style.display = 'block';
        quizLoading.style.display = 'none';
    }
});

generateFcForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const title = document.getElementById('fc-title').value;
    const topic = document.getElementById('fc-topic').value;
    const count = document.getElementById('fc-count').value;
    
    generateFcForm.style.display = 'none';
    fcLoading.style.display = 'flex';

    try {
        const response = await fetch(`${API_BASE}/flashcard-sets/generate`, {
            method: 'POST',
            headers: { 
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${token}` 
            },
            body: JSON.stringify({ title, topic, count })
        });

        if (response.status === 401 || response.status === 403) {
            closeModal();
            logoutBtn.click();
            return;
        }

        const data = await response.json();
        if (response.ok) {
            showToast('Flashcards generated successfully!', 'success');
            closeModal();
            fetchFlashcards();
        } else {
            const errorMsg = data.message || data.detail || 'Generation failed';
            showToast(errorMsg, 'error');
            generateFcForm.style.display = 'block';
            fcLoading.style.display = 'none';
        }
    } catch (err) {
        showToast('Network error during generation', 'error');
        generateFcForm.style.display = 'block';
        fcLoading.style.display = 'none';
    }
});

// UI Helpers
function showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = 'toast glass-panel';
    toast.style.borderColor = type === 'error' ? 'rgba(239, 68, 68, 0.5)' : 'rgba(99, 102, 241, 0.5)';
    toast.textContent = message;
    
    document.getElementById('toast-container').appendChild(toast);
    
    setTimeout(() => {
        toast.style.opacity = '0';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

// -------------------------------------------------------------
// Quiz Taking State and Logic
// -------------------------------------------------------------
let currentQuiz = null;
let currentQuestionIndex = 0;
let userAnswers = {};

async function startQuiz(quizId) {
    showToast('Loading quiz...', 'info');
    try {
        const response = await fetch(`${API_BASE}/quizzes/${quizId}`, {
            headers: { 'Authorization': `Bearer ${token}` }
        });
        
        if (!response.ok) throw new Error("Failed to load quiz");
        
        const data = await response.json();
        currentQuiz = data.quiz;
        currentQuestionIndex = 0;
        userAnswers = {};
        
        document.getElementById('qt-title').textContent = currentQuiz.title;
        document.getElementById('qt-results-container').style.display = 'none';
        document.getElementById('qt-question-container').style.display = 'block';
        
        showView('quiz-take');
        
        renderQuestion();
    } catch (err) {
        showToast('Error loading quiz', 'error');
    }
}

function renderQuestion() {
    if (!currentQuiz || !currentQuiz.questions || currentQuiz.questions.length === 0) {
        document.getElementById('qt-question-text').textContent = "This quiz has no questions.";
        document.getElementById('qt-options').innerHTML = '';
        return;
    }
    
    const question = currentQuiz.questions[currentQuestionIndex];
    document.getElementById('qt-progress').textContent = `Question ${currentQuestionIndex + 1} of ${currentQuiz.questions.length}`;
    document.getElementById('qt-question-text').textContent = question.question_text;
    
    const optionsContainer = document.getElementById('qt-options');
    optionsContainer.innerHTML = '';
    
    question.options.forEach((opt, idx) => {
        const optDiv = document.createElement('div');
        optDiv.className = 'quiz-option';
        const isSelected = userAnswers[currentQuestionIndex] === idx;
        if (isSelected) optDiv.classList.add('selected');
        
        optDiv.innerHTML = `
            <input type="radio" name="qt-option" id="opt-${idx}" ${isSelected ? 'checked' : ''}>
            <label for="opt-${idx}" style="cursor:pointer; width:100%">${opt.text}</label>
        `;
        optDiv.onclick = () => selectOption(idx);
        optionsContainer.appendChild(optDiv);
    });
    
    document.getElementById('qt-prev-btn').disabled = currentQuestionIndex === 0;
    
    const isLast = currentQuestionIndex === currentQuiz.questions.length - 1;
    document.getElementById('qt-next-btn').style.display = isLast ? 'none' : 'block';
    document.getElementById('qt-submit-btn').style.display = isLast ? 'block' : 'none';
}

function selectOption(idx) {
    userAnswers[currentQuestionIndex] = idx;
    renderQuestion();
}

document.getElementById('qt-prev-btn').onclick = () => {
    if (currentQuestionIndex > 0) {
        currentQuestionIndex--;
        renderQuestion();
    }
};

document.getElementById('qt-next-btn').onclick = () => {
    if (currentQuestionIndex < currentQuiz.questions.length - 1) {
        currentQuestionIndex++;
        renderQuestion();
    }
};

document.getElementById('qt-submit-btn').onclick = () => {
    let score = 0;
    let maxScore = 0;
    
    currentQuiz.questions.forEach((q, idx) => {
        maxScore += (q.points || 1);
        const selectedOptIdx = userAnswers[idx];
        if (selectedOptIdx !== undefined) {
            const selectedOpt = q.options[selectedOptIdx];
            if (selectedOpt && selectedOpt.is_correct) {
                score += (q.points || 1);
            }
        }
    });
    
    document.getElementById('qt-question-container').style.display = 'none';
    document.getElementById('qt-results-container').style.display = 'block';
    document.getElementById('qt-score-text').textContent = `${score}/${maxScore}`;
    
    const percentage = (score / maxScore) * 100;
    let msg = "Great job!";
    if (percentage < 50) msg = "Keep practicing!";
    if (percentage === 100) msg = "Perfect score!";
    document.getElementById('qt-score-message').textContent = msg;
};

// -------------------------------------------------------------
// Flashcard Studying State and Logic
// -------------------------------------------------------------
let currentFlashcardSet = null;
let currentCardIndex = 0;
let isFlipped = false;

async function studyFlashcards(setId) {
    showToast('Loading flashcards...', 'info');
    try {
        const response = await fetch(`${API_BASE}/flashcard-sets/${setId}`, {
            headers: { 'Authorization': `Bearer ${token}` }
        });
        
        if (!response.ok) throw new Error("Failed to load flashcards");
        
        const data = await response.json();
        currentFlashcardSet = data.flashcard_set;
        currentCardIndex = 0;
        isFlipped = false;
        
        document.getElementById('fc-title').textContent = currentFlashcardSet.title;
        showView('flashcard-study');
        
        renderFlashcard();
    } catch (err) {
        showToast('Error loading flashcards', 'error');
    }
}

function renderFlashcard() {
    const cardElement = document.getElementById('fc-card');
    isFlipped = false;
    cardElement.classList.remove('flipped');
    
    if (!currentFlashcardSet || !currentFlashcardSet.flashcards || currentFlashcardSet.flashcards.length === 0) {
        document.getElementById('fc-front-text').textContent = "This set has no cards.";
        document.getElementById('fc-back-text').textContent = "";
        return;
    }
    
    const card = currentFlashcardSet.flashcards[currentCardIndex];
    document.getElementById('fc-progress').textContent = `Card ${currentCardIndex + 1} of ${currentFlashcardSet.flashcards.length}`;
    document.getElementById('fc-front-text').textContent = card.term;
    document.getElementById('fc-back-text').textContent = card.definition;
    
    document.getElementById('fc-prev-btn').disabled = currentCardIndex === 0;
    document.getElementById('fc-next-btn').disabled = currentCardIndex === currentFlashcardSet.flashcards.length - 1;
}

function flipCard() {
    isFlipped = !isFlipped;
    const cardElement = document.getElementById('fc-card');
    if (isFlipped) {
        cardElement.classList.add('flipped');
    } else {
        cardElement.classList.remove('flipped');
    }
}

document.getElementById('fc-prev-btn').onclick = () => {
    if (currentCardIndex > 0) {
        currentCardIndex--;
        renderFlashcard();
    }
};

document.getElementById('fc-next-btn').onclick = () => {
    if (currentCardIndex < currentFlashcardSet.flashcards.length - 1) {
        currentCardIndex++;
        renderFlashcard();
    }
};


// Start
init();
