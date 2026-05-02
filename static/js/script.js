document.addEventListener('DOMContentLoaded', function() {
    // Live Search Functionality
    const searchInput = document.getElementById('productSearch');
    const productCards = document.querySelectorAll('.product-card');
    const categoryButtons = document.querySelectorAll('.btn-category');

    if (searchInput) {
        searchInput.addEventListener('input', function(e) {
            const searchTerm = e.target.value.toLowerCase();
            filterProducts(searchTerm, getActiveCategory());
        });
    }

    if (categoryButtons) {
        categoryButtons.forEach(button => {
            button.addEventListener('click', function() {
                categoryButtons.forEach(btn => btn.classList.remove('active'));
                this.classList.add('active');
                const category = this.getAttribute('data-category');
                const searchTerm = searchInput ? searchInput.value.toLowerCase() : '';
                filterProducts(searchTerm, category);
            });
        });
    }

    function getActiveCategory() {
        const activeBtn = document.querySelector('.btn-category.active');
        return activeBtn ? activeBtn.getAttribute('data-category') : 'all';
    }

    function filterProducts(searchTerm, category) {
        productCards.forEach(card => {
            const name = card.getAttribute('data-name').toLowerCase();
            const brand = card.getAttribute('data-brand').toLowerCase();
            const productCategory = card.getAttribute('data-category');

            const matchesSearch = name.includes(searchTerm) || brand.includes(searchTerm);
            const matchesCategory = category === 'all' || productCategory === category;

            if (matchesSearch && matchesCategory) {
                card.style.display = 'block';
                card.classList.add('fade-in');
            } else {
                card.style.display = 'none';
                card.classList.remove('fade-in');
            }
        });
    }

    // Navbar scroll effect
    window.addEventListener('scroll', function() {
        const navbar = document.querySelector('.navbar');
        if (window.scrollY > 50) {
            navbar.style.boxShadow = '0 4px 12px rgba(0,0,0,0.1)';
            navbar.style.padding = '0.5rem 0';
        } else {
            navbar.style.boxShadow = 'none';
            navbar.style.padding = '1rem 0';
        }
    });
});

// --- Voice Functionality ---

// Speak helper function
function speak(text) {
    if ('speechSynthesis' in window) {
        const utterance = new SpeechSynthesisUtterance(text);
        utterance.rate = 1.0;
        utterance.pitch = 1.0;
        window.speechSynthesis.speak(utterance);
    }
}

// Handle Voice Feedback for Icons
function handleVoiceFeedback(text) {
    speak(text);
}

// User Voice Search
function startVoiceSearch() {
    const searchInput = document.getElementById('productSearch');
    const voiceBtn = document.getElementById('voiceSearchBtn');
    
    if (!('webkitSpeechRecognition' in window)) {
        alert("Voice recognition is not supported in this browser. Please use Chrome.");
        return;
    }

    const recognition = new webkitSpeechRecognition();
    recognition.continuous = false;
    recognition.interimResults = false;
    recognition.lang = 'en-US';

    recognition.onstart = function() {
        voiceBtn.classList.add('recording');
        speak("Product name-ah sollunga...");
    };

    recognition.onresult = function(event) {
        // Clean transcript (remove dots, trim whitespace)
        const transcript = event.results[0][0].transcript.toLowerCase().replace(/[.?!]/g, "").trim();
        searchInput.value = transcript;
        
        // Reset category to 'all' to ensure broader search (all time show)
        const allCategoryBtn = document.querySelector('.btn-category[data-category="all"]');
        if (allCategoryBtn) {
            document.querySelectorAll('.btn-category').forEach(btn => btn.classList.remove('active'));
            allCategoryBtn.classList.add('active');
        }

        // Trigger the search with 'all' category
        filterProducts(transcript, 'all');
        speak(transcript + "-ah thedugiraen");
    };

    recognition.onerror = function(event) {
        console.error("Speech recognition error", event.error);
        voiceBtn.classList.remove('recording');
    };

    recognition.onend = function() {
        voiceBtn.classList.remove('recording');
    };

    recognition.start();
}

// Admin Voice Commands
function startAdminVoiceCommands() {
    const voiceBtn = document.getElementById('adminVoiceBtn');
    
    if (!('webkitSpeechRecognition' in window)) {
        alert("Voice recognition is not supported in this browser.");
        return;
    }

    const recognition = new webkitSpeechRecognition();
    recognition.continuous = false;
    recognition.lang = 'en-US';

    recognition.onstart = function() {
        voiceBtn.classList.add('btn-admin-voice', 'recording');
        speak("System ready. Command-ah sollunga.");
    };

    recognition.onresult = function(event) {
        const command = event.results[0][0].transcript.toLowerCase();
        console.log("Admin Command:", command);

        if (command.includes("add") || command.includes("new product")) {
            speak("Product add panra page-ku poguthu.");
            setTimeout(() => {
                window.location.href = "/product/add";
            }, 1000);
        } 
        else if (command.includes("edit")) {
            const productName = command.replace("edit", "").trim();
            executeTableAction(productName, "edit");
        } 
        else if (command.includes("delete")) {
            const productName = command.replace("delete", "").trim();
            executeTableAction(productName, "delete");
        }
        else {
            speak("Puriyala. Add, Edit, illa Delete-unnu sollunga.");
        }
    };

    recognition.onend = function() {
        voiceBtn.classList.remove('btn-admin-voice', 'recording');
    };

    recognition.start();
}

// Helper to find and click buttons in the products table
function executeTableAction(name, action) {
    if (!name) {
        speak("Product name-ah clear-ah sollunga.");
        return;
    }

    const rows = document.querySelectorAll("tbody tr");
    let found = false;

    rows.forEach(row => {
        const productNameElement = row.querySelector(".fw-bold");
        if (productNameElement && productNameElement.innerText.toLowerCase().includes(name)) {
            found = true;
            const btn = row.querySelector(`.btn-outline-${action === 'edit' ? 'primary' : 'danger'}`);
            if (btn) {
                speak(name + (action === 'edit' ? "-ah open panraen" : "-ah delete panraen"));
                setTimeout(() => btn.click(), 1000);
            }
        }
    });

    if (!found) {
        speak(name + "-nu entha product-um illa");
    }
}
