// SynaptoPulse "Pulse" Companion & Intelligent Assistant Script

document.addEventListener('DOMContentLoaded', () => {
    const toggleBtn = document.getElementById('chatbotToggle');
    const chatbotWindow = document.getElementById('chatbotWindow');
    const closeBtn = document.getElementById('chatbotClose');
    const chatForm = document.getElementById('chatbotForm');
    const chatInput = document.getElementById('chatbotInput');
    const chatBody = document.getElementById('chatbotBody');
    const quickBtns = document.querySelectorAll('.quick-prompt-btn');
    
    // Pulse Companion Elements
    const companionContainer = document.getElementById('pulseCompanion');
    const speechBubble = document.getElementById('pulseSpeechBubble');
    const speechText = document.getElementById('pulseSpeechText');
    const speechActionBtn = document.getElementById('pulseSpeechActionBtn');
    const speechActionLabel = document.getElementById('pulseSpeechActionLabel');
    const speechCloseBtn = document.getElementById('speechCloseBtn');
    const visorEyesGroup = document.getElementById('pulseVisorEyes');
    const modeBadge = document.getElementById('currentModeBadge');
    const personalityChips = document.querySelectorAll('.personality-chip');

    let currentPersonality = sessionStorage.getItem('pulse_personality') || 'mentor';

    // ----------------------------------------------------
    // 1. PULSE EXPRESSIONS ENGINE
    // ----------------------------------------------------
    const EYE_EXPRESSIONS = {
        happy: `
            <path class="pulse-eye-left" d="M 25 32 Q 29 26 33 32" stroke="#38bdf8" stroke-width="2.5" stroke-linecap="round" fill="none"/>
            <path class="pulse-eye-right" d="M 43 32 Q 47 26 51 32" stroke="#38bdf8" stroke-width="2.5" stroke-linecap="round" fill="none"/>
        `,
        thinking: `
            <circle cx="29" cy="31" r="2.5" fill="#38bdf8"/>
            <line x1="43" y1="31" x2="51" y2="31" stroke="#38bdf8" stroke-width="2.5" stroke-linecap="round"/>
        `,
        celebration: `
            <!-- Left Star -->
            <polygon points="29,26 30.5,29.5 34,29.5 31,31.5 32.5,35 29,33 25.5,35 27,31.5 24,29.5 27.5,29.5" fill="#fbbf24"/>
            <!-- Right Star -->
            <polygon points="47,26 48.5,29.5 52,29.5 49,31.5 50.5,35 47,33 43.5,35 45,31.5 42,29.5 45.5,29.5" fill="#fbbf24"/>
        `,
        focus: `
            <line x1="24" y1="31" x2="33" y2="31" stroke="#a78bfa" stroke-width="3" stroke-linecap="round"/>
            <line x1="43" y1="31" x2="52" y2="31" stroke="#a78bfa" stroke-width="3" stroke-linecap="round"/>
        `,
        friend: `
            <!-- Left Wink: > -->
            <path d="M 25 28 L 30 31 L 25 34" stroke="#34d399" stroke-width="2.5" stroke-linecap="round" fill="none"/>
            <!-- Right Happy: ^ -->
            <path d="M 43 32 Q 47 26 51 32" stroke="#34d399" stroke-width="2.5" stroke-linecap="round" fill="none"/>
        `
    };

    function setPulseEyes(expressionName) {
        if (!visorEyesGroup) return;
        const svgContent = EYE_EXPRESSIONS[expressionName] || EYE_EXPRESSIONS.happy;
        visorEyesGroup.innerHTML = svgContent;
    }

    // ----------------------------------------------------
    // 2. PERSONALITY SELECTOR MODES
    // ----------------------------------------------------
    function applyPersonality(mode) {
        currentPersonality = mode;
        sessionStorage.setItem('pulse_personality', mode);

        personalityChips.forEach(chip => {
            if (chip.getAttribute('data-mode') === mode) {
                chip.classList.add('active');
            } else {
                chip.classList.remove('active');
            }
        });

        if (modeBadge) {
            const labels = {
                mentor: '🧠 Mentor',
                celebration: '🎉 Celebration',
                focus: '🎯 Focus',
                friend: '😂 Friend'
            };
            modeBadge.innerText = labels[mode] || '🧠 Mentor';
            
            const badgeClasses = {
                mentor: 'badge-primary',
                celebration: 'badge-warning',
                focus: 'badge-primary',
                friend: 'badge-success'
            };
            modeBadge.className = `badge ${badgeClasses[mode] || 'badge-primary'}`;
        }

        // Set eye expression based on mode
        if (mode === 'celebration') {
            setPulseEyes('celebration');
        } else if (mode === 'focus') {
            setPulseEyes('focus');
        } else if (mode === 'friend') {
            setPulseEyes('friend');
        } else {
            setPulseEyes('happy');
        }
    }

    personalityChips.forEach(chip => {
        chip.addEventListener('click', () => {
            const mode = chip.getAttribute('data-mode');
            if (mode) applyPersonality(mode);
        });
    });

    // Initialize saved personality
    applyPersonality(currentPersonality);

    // ----------------------------------------------------
    // 3. CONTEXTUAL SPEECH BUBBLE LOGIC
    // ----------------------------------------------------
    if (companionContainer && speechBubble) {
        const studentName = companionContainer.getAttribute('data-student-name');
        const studentRole = companionContainer.getAttribute('data-student-role');
        const studentStreak = parseInt(companionContainer.getAttribute('data-student-streak') || '1', 10);
        
        let bubbleContent = null;
        let actionPrompt = 'Quiz me on SQL';

        if (studentRole === 'student' && studentName) {
            // Check if there is a weak topic recommendation on page
            const weakCallout = document.querySelector('.hud-ai-recommendation');
            if (weakCallout) {
                bubbleContent = {
                    text: `🧐 Hmm… SQL Joins & Normalization look a little tricky today. Let's practice 5 questions together!`,
                    label: `Practice 5 Questions`,
                    prompt: `What should I study next to improve my weak topics?`
                };
                setPulseEyes('thinking');
            } else if (studentStreak >= 3) {
                bubbleContent = {
                    text: `🔥 ${studentStreak} DAYS! You're on fire, ${studentName}! Ready for today's mission?`,
                    label: `Today's Mission`,
                    prompt: `What is my learning goal today?`
                };
                setPulseEyes('celebration');
            } else {
                bubbleContent = {
                    text: `👋 Hey ${studentName}! Ready for today's DBMS mission?`,
                    label: `Let's Go!`,
                    prompt: `Quiz me on databases`
                };
                setPulseEyes('happy');
            }
        } else {
            // Guest or prospective student
            bubbleContent = {
                text: `👀 I haven't seen you today... shall we do a 5-minute challenge?`,
                label: `5-Min Challenge`,
                prompt: `Quiz me on SQL joins`
            };
            setPulseEyes('happy');
        }

        if (bubbleContent) {
            speechText.innerText = bubbleContent.text;
            speechActionLabel.innerText = bubbleContent.label;
            actionPrompt = bubbleContent.prompt;

            // Show speech bubble smoothly after short delay
            setTimeout(() => {
                if (chatbotWindow && chatbotWindow.style.display !== 'flex') {
                    speechBubble.style.display = 'block';
                }
            }, 1200);

            if (speechActionBtn) {
                speechActionBtn.addEventListener('click', (e) => {
                    e.stopPropagation();
                    speechBubble.style.display = 'none';
                    openChatWithPrompt(actionPrompt);
                });
            }

            if (speechCloseBtn) {
                speechCloseBtn.addEventListener('click', (e) => {
                    e.stopPropagation();
                    speechBubble.style.display = 'none';
                });
            }
        }
    }

    // ----------------------------------------------------
    // 4. CHAT WINDOW TOGGLE & POSITIONING
    // ----------------------------------------------------
    if (toggleBtn && chatbotWindow) {
        toggleBtn.addEventListener('click', () => {
            const isVisible = chatbotWindow.style.display === 'flex';
            chatbotWindow.style.display = isVisible ? 'none' : 'flex';
            if (speechBubble) speechBubble.style.display = 'none';
            if (!isVisible && chatInput) {
                setTimeout(() => chatInput.focus(), 100);
            }
        });
    }

    if (closeBtn && chatbotWindow) {
        closeBtn.addEventListener('click', () => {
            chatbotWindow.style.display = 'none';
            // Restore eyes to current personality
            applyPersonality(currentPersonality);
        });
    }

    function openChatWithPrompt(promptText) {
        if (!chatbotWindow) return;
        chatbotWindow.style.display = 'flex';
        if (speechBubble) speechBubble.style.display = 'none';
        handleSend(promptText);
    }

    // ----------------------------------------------------
    // 5. LIGHTWEIGHT MARKDOWN TO HTML FORMATTER
    // ----------------------------------------------------
    function formatBotMarkdown(text) {
        if (!text) return '';

        let formatted = text
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;');

        // Code blocks: ```sql\n...```
        formatted = formatted.replace(/```(?:sql|python|bash)?\n?([\s\S]*?)```/g, '<pre><code>$1</code></pre>');

        // Inline code: `code`
        formatted = formatted.replace(/`([^`]+)`/g, '<code>$1</code>');

        // Bold: **text**
        formatted = formatted.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');

        // Italic: *text*
        formatted = formatted.replace(/\*([^*]+)\*/g, '<em>$1</em>');

        // Bullet points: • or -
        formatted = formatted.replace(/^[•\-]\s+(.*)$/gm, '<li style="margin-left:1.2rem;">$1</li>');

        // Newlines to line breaks (outside pre)
        const parts = formatted.split(/(<pre>[\s\S]*?<\/pre>)/);
        for (let i = 0; i < parts.length; i++) {
            if (!parts[i].startsWith('<pre>')) {
                parts[i] = parts[i].replace(/\n/g, '<br>');
            }
        }
        return parts.join('');
    }

    // Append Message to Chat Window
    function appendMessage(text, sender = 'bot') {
        const msgDiv = document.createElement('div');
        msgDiv.className = `chat-bubble ${sender}-message`;
        
        if (sender === 'bot') {
            msgDiv.innerHTML = formatBotMarkdown(text);
        } else {
            msgDiv.textContent = text;
        }

        chatBody.appendChild(msgDiv);
        chatBody.scrollTop = chatBody.scrollHeight;
    }

    // Send Message Handler
    async function handleSend(userMsg) {
        if (!userMsg) return;
        appendMessage(userMsg, 'user');
        
        // Change Pulse eyes to thinking mode
        setPulseEyes('thinking');

        // Show typing indicator
        const typingDiv = document.createElement('div');
        typingDiv.className = 'chat-bubble bot-message typing';
        typingDiv.innerHTML = `<span style="display:flex; align-items:center; gap:0.4rem; color:var(--text-muted);"><span class="pulse-dot" style="width:6px; height:6px;"></span> Pulse is thinking...</span>`;
        chatBody.appendChild(typingDiv);
        chatBody.scrollTop = chatBody.scrollHeight;

        try {
            const res = await fetch('/api/chatbot', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    message: userMsg,
                    personality: currentPersonality
                })
            });
            const data = await res.json();
            typingDiv.remove();
            appendMessage(data.reply || 'I am here to guide your database learning journey!', 'bot');
            
            // Revert eyes to mode expression
            if (currentPersonality === 'celebration') {
                setPulseEyes('celebration');
            } else if (currentPersonality === 'focus') {
                setPulseEyes('focus');
            } else if (currentPersonality === 'friend') {
                setPulseEyes('friend');
            } else {
                setPulseEyes('happy');
            }
        } catch (err) {
            typingDiv.remove();
            appendMessage('Connecting to Pulse...', 'bot');
            setPulseEyes('happy');
        }
    }

    if (chatForm) {
        chatForm.addEventListener('submit', (e) => {
            e.preventDefault();
            const text = chatInput.value.trim();
            if (text) {
                chatInput.value = '';
                handleSend(text);
            }
        });
    }

    // Quick Prompts Buttons
    quickBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            const prompt = btn.getAttribute('data-prompt');
            if (prompt) handleSend(prompt);
        });
    });
});
