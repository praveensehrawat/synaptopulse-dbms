// SynaptoPulse Main Frontend Scripts

document.addEventListener('DOMContentLoaded', () => {
    // 1. Auto dismiss alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        setTimeout(() => {
            alert.style.opacity = '0';
            alert.style.transition = 'opacity 0.5s ease';
            setTimeout(() => alert.remove(), 500);
        }, 5000);
    });

    // 2. Real-Time Course Search & Filter Functionality
    const searchInput = document.getElementById('courseSearch');
    if (searchInput) {
        searchInput.addEventListener('input', (e) => {
            const query = e.target.value.toLowerCase().trim();
            const courseCards = document.querySelectorAll('.course-card');
            
            courseCards.forEach(card => {
                const title = card.getAttribute('data-title') || '';
                const desc = card.getAttribute('data-desc') || '';
                const instructor = card.getAttribute('data-instructor') || '';
                
                if (title.toLowerCase().includes(query) || 
                    desc.toLowerCase().includes(query) || 
                    instructor.toLowerCase().includes(query)) {
                    card.style.display = 'flex';
                } else {
                    card.style.display = 'none';
                }
            });
        });
    }

    // 3. Category Filter Pills on Course Catalog
    const categoryPills = document.querySelectorAll('.category-pill');
    if (categoryPills.length > 0) {
        categoryPills.forEach(pill => {
            pill.addEventListener('click', () => {
                categoryPills.forEach(p => p.classList.remove('active'));
                pill.classList.add('active');
                
                const filter = pill.getAttribute('data-filter');
                const cards = document.querySelectorAll('.course-card');
                
                cards.forEach(card => {
                    const title = (card.getAttribute('data-title') || '').toLowerCase();
                    const desc = (card.getAttribute('data-desc') || '').toLowerCase();
                    
                    if (filter === 'all') {
                        card.style.display = 'flex';
                    } else if (filter === 'dbms') {
                        if (title.includes('database') || title.includes('sql') || desc.includes('database') || desc.includes('sql')) {
                            card.style.display = 'flex';
                        } else {
                            card.style.display = 'none';
                        }
                    } else if (filter === 'web') {
                        if (title.includes('web') || title.includes('flask') || desc.includes('web') || desc.includes('api')) {
                            card.style.display = 'flex';
                        } else {
                            card.style.display = 'none';
                        }
                    } else if (filter === 'algorithms') {
                        if (title.includes('algorithm') || title.includes('structure') || desc.includes('algorithm') || desc.includes('tree')) {
                            card.style.display = 'flex';
                        } else {
                            card.style.display = 'none';
                        }
                    }
                });
            });
        });
    }

    // 4. Tab Switching Helper
    const tabBtns = document.querySelectorAll('.tab-btn');
    const tabContents = document.querySelectorAll('.tab-content');

    tabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            const target = btn.getAttribute('data-tab');
            
            tabBtns.forEach(b => b.classList.remove('active'));
            tabContents.forEach(c => c.style.display = 'none');
            
            btn.classList.add('active');
            const targetEl = document.getElementById(target);
            if (targetEl) targetEl.style.display = 'block';
        });
    });

    // 5. Animated Number Counter
    const counters = document.querySelectorAll('.count-up');
    counters.forEach(counter => {
        const target = parseInt(counter.getAttribute('data-target') || '0', 10);
        if (isNaN(target) || target <= 0) return;
        
        let count = 0;
        const speed = Math.max(1, Math.ceil(target / 40));
        const timer = setInterval(() => {
            count += speed;
            if (count >= target) {
                counter.innerText = target;
                clearInterval(timer);
            } else {
                counter.innerText = count;
            }
        }, 30);
    });

    // 6. Interactive Daily DBMS Brain-Teaser Challenge
    const challengeContainer = document.getElementById('dailyChallenge');
    if (challengeContainer) {
        let currentChallengeId = 1;

        // Fetch today's challenge from API
        fetch('/api/daily_challenge')
            .then(res => res.json())
            .then(data => {
                if (data && data.question) {
                    currentChallengeId = data.id;
                    const qText = document.getElementById('challengeQuestionText');
                    const topicBadge = document.getElementById('challengeTopicBadge');
                    const xpBadge = document.getElementById('challengeXpBadge');
                    const optContainer = document.getElementById('challengeOptionsContainer');
                    
                    if (qText) qText.innerText = data.question;
                    if (topicBadge) topicBadge.innerText = data.topic;
                    if (xpBadge) xpBadge.innerText = data.xp;
                    
                    if (optContainer && data.options) {
                        optContainer.innerHTML = '';
                        const letters = ['A', 'B', 'C', 'D'];
                        data.options.forEach((opt, idx) => {
                            const btn = document.createElement('button');
                            btn.className = 'challenge-opt-btn';
                            btn.setAttribute('data-index', idx);
                            btn.innerHTML = `<span style="font-weight:700; color:var(--secondary);">${letters[idx]}</span> ${opt}`;
                            optContainer.appendChild(btn);
                        });
                        attachChallengeListeners(currentChallengeId);
                    }
                }
            })
            .catch(() => {
                // Fallback to static options if fetch fails
                attachChallengeListeners(1);
            });

        function attachChallengeListeners(challengeId) {
            const optButtons = document.querySelectorAll('.challenge-opt-btn');
            const feedbackEl = document.getElementById('challengeFeedback');
            
            optButtons.forEach(btn => {
                btn.addEventListener('click', async () => {
                    const selectedIdx = parseInt(btn.getAttribute('data-index'), 10);
                    optButtons.forEach(b => b.setAttribute('disabled', 'true'));
                    
                    try {
                        const res = await fetch('/api/daily_challenge', {
                            method: 'POST',
                            headers: { 'Content-Type': 'application/json' },
                            body: JSON.stringify({
                                challenge_id: challengeId,
                                selected_index: selectedIdx
                            })
                        });
                        const result = await res.json();
                        
                        // Highlight buttons
                        optButtons.forEach(b => {
                            const bIdx = parseInt(b.getAttribute('data-index'), 10);
                            if (bIdx === result.correct_index) {
                                b.classList.add('correct');
                                b.innerHTML += ` <i class="fa-solid fa-circle-check" style="margin-left:auto; color:#10b981;"></i>`;
                            } else if (bIdx === selectedIdx && !result.correct) {
                                b.classList.add('wrong');
                                b.innerHTML += ` <i class="fa-solid fa-circle-xmark" style="margin-left:auto; color:#ef4444;"></i>`;
                            }
                        });

                        // Display Feedback
                        if (feedbackEl) {
                            feedbackEl.style.display = 'block';
                            if (result.correct) {
                                feedbackEl.style.background = 'rgba(16, 185, 129, 0.15)';
                                feedbackEl.style.border = '1px solid rgba(16, 185, 129, 0.4)';
                                feedbackEl.style.color = '#34d399';
                                feedbackEl.innerHTML = `
                                    <div style="font-weight:700; font-size:1.05rem; margin-bottom:0.35rem;">
                                        🎉 Brilliant! Correct Answer (${result.xp})
                                    </div>
                                    <div style="color:var(--text-main); font-size:0.88rem;">${result.explanation}</div>
                                `;
                                triggerConfettiBurst();
                            } else {
                                feedbackEl.style.background = 'rgba(239, 68, 68, 0.15)';
                                feedbackEl.style.border = '1px solid rgba(239, 68, 68, 0.4)';
                                feedbackEl.style.color = '#f87171';
                                feedbackEl.innerHTML = `
                                    <div style="font-weight:700; font-size:1.05rem; margin-bottom:0.35rem;">
                                        Keep practicing! Here's the concept explanation:
                                    </div>
                                    <div style="color:var(--text-main); font-size:0.88rem;">${result.explanation}</div>
                                `;
                            }
                        }
                    } catch (e) {
                        console.error("Failed to check daily challenge:", e);
                    }
                });
            });
        }
    }

    // 7. Confetti Burst Animation Effect (Lightweight pure CSS/DOM)
    function triggerConfettiBurst() {
        const challengeBox = document.getElementById('dailyChallenge');
        if (!challengeBox) return;
        
        const colors = ['#6366f1', '#06b6d4', '#10b981', '#f59e0b', '#ec4899'];
        for (let i = 0; i < 35; i++) {
            const confetti = document.createElement('div');
            const color = colors[Math.floor(Math.random() * colors.length)];
            const size = Math.random() * 8 + 6;
            const left = Math.random() * 90 + 5;
            
            confetti.style.cssText = `
                position: absolute;
                top: 50%;
                left: ${left}%;
                width: ${size}px;
                height: ${size * 0.6}px;
                background: ${color};
                border-radius: 2px;
                pointer-events: none;
                z-index: 100;
                transform: rotate(${Math.random() * 360}deg);
                opacity: 1;
                transition: all 1.2s cubic-bezier(0.25, 1, 0.5, 1);
            `;
            challengeBox.appendChild(confetti);

            setTimeout(() => {
                const moveX = (Math.random() - 0.5) * 200;
                const moveY = (Math.random() - 1) * 150;
                confetti.style.transform = `translate(${moveX}px, ${moveY}px) rotate(${Math.random() * 720}deg)`;
                confetti.style.opacity = '0';
            }, 20);

            setTimeout(() => confetti.remove(), 1300);
        }
    }

    // 8. "Practice with AI" Button Integration
    const askBotWeakTopicBtn = document.getElementById('askBotWeakTopicBtn');
    if (askBotWeakTopicBtn) {
        askBotWeakTopicBtn.addEventListener('click', () => {
            const toggle = document.getElementById('chatbotToggle');
            const chatbotWindow = document.getElementById('chatbotWindow');
            if (toggle && chatbotWindow) {
                chatbotWindow.style.display = 'flex';
                const chatInput = document.getElementById('chatbotInput');
                if (chatInput) {
                    chatInput.value = 'What should I study next to improve my weak topics?';
                    const form = document.getElementById('chatbotForm');
                    if (form) {
                        form.dispatchEvent(new Event('submit', { cancelable: true }));
                    }
                }
            }
        });
    }
});
