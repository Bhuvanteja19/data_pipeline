document.addEventListener('DOMContentLoaded', () => {
    const uploadForm = document.getElementById('uploadForm');
    const dropZone = document.getElementById('dropZone');
    const fileInput = document.getElementById('fileInput');
    const fileList = document.getElementById('fileList');
    const visualSection = document.getElementById('visualSection');
    const resultSection = document.getElementById('resultSection');
    const tableHead = document.getElementById('tableHead');
    const tableBody = document.getElementById('tableBody');
    const downloadBtn = document.getElementById('downloadBtn');
    const processBtn = document.getElementById('processBtn');
    const themeToggle = document.getElementById('themeToggle');
    const loadHistoryBtn = document.getElementById('loadHistoryBtn');
    const historyHead = document.getElementById('historyHead');
    const historyBody = document.getElementById('historyBody');
    const btnText = processBtn.querySelector('.btn-text');
    const loader = processBtn.querySelector('.loader');

    // --- Dynamic UI Generation ---
    function initBackground() {
        const particlesContainer = document.querySelector('.particles');
        const dataStreamContainer = document.createElement('div');
        dataStreamContainer.className = 'data-stream';
        document.body.appendChild(dataStreamContainer);

        // Clear hardcoded particles
        particlesContainer.innerHTML = '';

        // Generate Particles
        for (let i = 0; i < 15; i++) {
            createParticle(particlesContainer);
        }

        // Generate Data Streams
        for (let i = 0; i < 8; i++) {
            createStreamLine(dataStreamContainer);
        }
    }

    function createParticle(container) {
        const p = document.createElement('div');
        p.className = 'particle';
        const size = Math.random() * 5 + 2;
        p.style.width = `${size}px`;
        p.style.height = `${size}px`;
        p.style.left = `${Math.random() * 100}%`;
        p.style.animationDuration = `${Math.random() * 10 + 10}s`;
        p.style.animationDelay = `${Math.random() * 5}s`;
        container.appendChild(p);
    }

    function createStreamLine(container) {
        const line = document.createElement('div');
        line.className = 'stream-line';
        line.style.left = `${Math.random() * 100}%`;
        line.style.animationDuration = `${Math.random() * 3 + 2}s`;
        line.style.animationDelay = `${Math.random() * 5}s`;
        container.appendChild(line);
    }

    initBackground();

    // Theme Logic
    themeToggle.addEventListener('click', () => {
        const isLight = document.documentElement.getAttribute('data-theme') === 'light';
        document.documentElement.setAttribute('data-theme', isLight ? 'dark' : 'light');
        themeToggle.querySelector('i').className = isLight ? 'fas fa-moon' : 'fas fa-sun';
    });

    let selectedFiles = [];
    let charts = {};

    // --- Drop Zone Logic ---
    dropZone.addEventListener('click', () => fileInput.click());

    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropZone.classList.add('dragover');
    });

    ['dragleave', 'drop'].forEach(evt => {
        dropZone.addEventListener(evt, () => dropZone.classList.remove('dragover'));
    });

    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        handleFiles(e.dataTransfer.files);
    });

    fileInput.addEventListener('change', (e) => {
        handleFiles(e.target.files);
    });

    function handleFiles(files) {
        for (let file of files) {
            if (!selectedFiles.find(f => f.name === file.name)) {
                selectedFiles.push(file);
                renderFileList();
            }
        }
    }

    function renderFileList() {
        fileList.innerHTML = '';
        if (selectedFiles.length > 0) {
            dropZone.classList.add('has-files');
        } else {
            dropZone.classList.remove('has-files');
        }
        
        selectedFiles.forEach((file, index) => {
            const item = document.createElement('div');
            item.className = 'file-item';
            item.innerHTML = `
                <span><i class="far fa-file-alt"></i> ${file.name}</span>
                <i class="fas fa-times delete-file" data-index="${index}" style="cursor:pointer; color:var(--text-muted);"></i>
            `;
            fileList.appendChild(item);
        });

        document.querySelectorAll('.delete-file').forEach(btn => {
            btn.addEventListener('click', (e) => {
                selectedFiles.splice(e.target.dataset.index, 1);
                renderFileList();
            });
        });
    }

    // --- Upload & Process ---
    uploadForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        if (selectedFiles.length === 0) {
            alert('Please select at least one file.');
            return;
        }
        
        btnText.style.display = 'none';
        loader.style.display = 'block';
        processBtn.disabled = true;

        const formData = new FormData();
        selectedFiles.forEach(file => formData.append('files', file));

        try {
            const response = await fetch('/upload', {
                method: 'POST',
                body: formData
            });

            const result = await response.json();

            if (response.ok) {
                displayCharts(result.stats);
                displayInsights(result.insights);
                displayAchievements(result.achievements);
                displayResults(result);
                visualSection.style.display = 'grid';
                resultSection.style.display = 'block';
            } else {
                alert(`Error: ${result.error}`);
            }
        } catch (error) {
            alert('An error occurred during processing.');
            console.error(error);
        } finally {
            btnText.style.display = 'block';
            loader.style.display = 'none';
            processBtn.disabled = false;
        }
    });

    // --- Visualization Logic ---
    function displayCharts(stats) {
        // Destroy existing charts
        Object.values(charts).forEach(chart => chart.destroy());

        const chartConfig = (type, data, labels, label) => ({
            type: type,
            data: {
                labels: labels,
                datasets: [{
                    label: label || '',
                    data: data,
                    backgroundColor: type === 'pie' ? ['#6366f1', '#a855f7', '#22d3ee', '#10b981', '#f43f5e'] : 'rgba(99, 102, 241, 0.7)',
                    borderColor: type === 'line' ? '#22d3ee' : (type === 'bar' ? '#6366f1' : 'transparent'),
                    borderWidth: 2,
                    pointBackgroundColor: '#22d3ee',
                    pointBorderColor: '#ffffff',
                    pointHoverRadius: 6,
                    tension: 0.4,
                    fill: type === 'line' ? 'origin' : false
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: type === 'pie', labels: { color: '#94a3b8' } } },
                scales: type !== 'pie' ? {
                    y: { grid: { 
    color: 'rgba(255,255,255,0.05)'
}, ticks: { color: '#94a3b8' } },
                    x: { grid: { display: false }, ticks: { color: '#94a3b8' } }
                } : {}
            }
        });

        if (stats.bar.labels.length > 0) {
            charts.bar = new Chart(document.getElementById('barChart'), chartConfig('bar', stats.bar.data, stats.bar.labels, stats.bar.label));
        }
        
        if (stats.pie.data.some(v => v > 0)) {
            charts.pie = new Chart(document.getElementById('pieChart'), chartConfig('pie', stats.pie.data, stats.pie.labels));
        }

        if (stats.line.labels.length > 0) {
            charts.line = new Chart(document.getElementById('lineChart'), chartConfig('line', stats.line.data, stats.line.labels, stats.line.label || 'Performance Trend'));
        }
    }

    function displayInsights(insights) {
        const panel = document.getElementById('insightsPanel');
        const list = document.getElementById('insightsList');
        list.innerHTML = '';
        
        if (insights && insights.length > 0) {
            panel.style.display = 'block';
            insights.forEach((text, index) => {
                const li = document.createElement('li');
                li.style.opacity = '0';
                li.style.transform = 'translateX(-20px)';
                li.style.transition = `all 0.5s ease ${index * 0.2}s`;
                li.innerHTML = `<i class="fas fa-lightbulb" style="color:var(--accent)"></i> <span></span>`;
                list.appendChild(li);
                
                // Typewriter effect
                setTimeout(() => {
                    li.style.opacity = '1';
                    li.style.transform = 'translateX(0)';
                    typeWriter(text, li.querySelector('span'));
                }, 100);
            });
        } else {
            panel.style.display = 'none';
        }
    }

    function typeWriter(text, element, speed = 30) {
        let i = 0;
        function type() {
            if (i < text.length) {
                element.innerHTML += text.charAt(i);
                i++;
                setTimeout(type, speed);
            }
        }
        type();
    }

    function displayAchievements(achievements) {
        const container = document.getElementById('achievementsSection');
        container.innerHTML = '';
        
        if (achievements && achievements.length > 0) {
            achievements.forEach(item => {
                const card = document.createElement('div');
                card.className = 'achievement-card';
                card.innerHTML = `
                    <div class="achievement-icon">
                        <i class="fas ${item.icon}"></i>
                    </div>
                    <div class="achievement-info">
                        <h4>${item.title}</h4>
                        <div class="student-name">${item.student}</div>
                        <div class="achievement-value">${item.value}</div>
                    </div>
                `;
                container.appendChild(card);
            });
            container.style.display = 'grid';
        } else {
            container.style.display = 'none';
        }
    }

    loadHistoryBtn.addEventListener('click', fetchHistory);

    async function fetchHistory() {
        try {
            const response = await fetch('/history');
            const data = await response.json();
            if (response.ok) {
                renderTable(data, historyHead, historyBody);
            } else {
                alert('Failed to load history');
            }
        } catch (error) {
            console.error(error);
        }
    }

    function renderTable(data, headElem, bodyElem) {
        if (!data || data.length === 0) return;
        headElem.innerHTML = '';
        bodyElem.innerHTML = '';

        // Explicit Order for "Processing Complete"
        const preferredOrder = ['name', 'id', 'student_id', 'student id', 'assignment', 'marks', 'grade', 'final_score', 'status'];
        const allKeys = Object.keys(data[0]).filter(h => h !== '_id');
        
        // Sort keys based on preferredOrder
        const headers = allKeys.sort((a, b) => {
            let idxA = preferredOrder.findIndex(k => a.toLowerCase().includes(k));
            let idxB = preferredOrder.findIndex(k => b.toLowerCase().includes(k));
            if (idxA === -1) idxA = 100;
            if (idxB === -1) idxB = 100;
            return idxA - idxB;
        });

        headers.forEach(header => {
            const th = document.createElement('th');
            th.textContent = header.replace('_', ' ');
            headElem.appendChild(th);
        });

        data.forEach(row => {
            const tr = document.createElement('tr');
            headers.forEach(header => {
                const td = document.createElement('td');
                const val = row[header];
                if (header.toLowerCase().includes('status')) {
                    const badge = document.createElement('span');
                    badge.classList.add('status-badge');
                    badge.classList.add(val === 'Pass' ? 'status-pass' : 'status-fail');
                    badge.textContent = val;
                    td.appendChild(badge);
                } else if (typeof val === 'number' && !Number.isInteger(val)) {
                    td.textContent = val.toFixed(2);
                } else {
                    td.textContent = val !== null && val !== undefined ? val : '-';
                }

                // Custom Highlight for Sita Priya
                if (String(val).trim() === 'Sita Priya') {
                    td.classList.add('highlight-pink');
                }

                tr.appendChild(td);
            });
            bodyElem.appendChild(tr);
        });
    }

    function displayResults(result) {
        renderTable(result.data, tableHead, tableBody);
        downloadBtn.href = result.download_url;
        visualSection.scrollIntoView({ behavior: 'smooth' });
    }
});
