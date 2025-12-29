/* --- ANTI-GRAVITY PHYSICS ENGINE --- */
const canvas = document.getElementById('gravity-canvas');
const ctx = canvas.getContext('2d');
let particles = [];
const mouse = { x: null, y: null, radius: 150 };

window.addEventListener('mousemove', (e) => {
  mouse.x = e.x;
  mouse.y = e.y;
});

class Particle {
  constructor() { this.init(); }
  init() {
    this.x = Math.random() * canvas.width;
    this.y = Math.random() * canvas.height;
    this.size = Math.random() * 3 + 1;
    this.speedY = Math.random() * 0.5 + 0.2;
    const gColors = ['#4285f4', '#ea4335', '#fbbc05', '#34a853'];
    this.color = document.body.classList.contains('google') ? gColors[Math.floor(Math.random()*4)] : '#8ab4f8';
  }
  draw() {
    ctx.fillStyle = this.color;
    ctx.beginPath(); ctx.arc(this.x, this.y, this.size, 0, Math.PI * 2); ctx.fill();
  }
  update() {
    this.y += this.speedY;
    if (this.y > canvas.height) this.y = -5;
    let dx = mouse.x - this.x;
    let dy = mouse.y - this.y;
    let dist = Math.sqrt(dx*dx + dy*dy);
    if (dist < mouse.radius) {
      this.x -= (dx/dist) * 5;
      this.y -= (dy/dist) * 5;
    }
  }
}

function initCanvas() {
  canvas.width = window.innerWidth; canvas.height = window.innerHeight;
  particles = [];
  for(let i=0; i<100; i++) particles.push(new Particle());
}

function animate() {
  ctx.clearRect(0,0,canvas.width, canvas.height);
  particles.forEach(p => { p.update(); p.draw(); });
  requestAnimationFrame(animate);
}

/* --- THEME SWITCHER --- */
function changeTheme() {
  const theme = document.getElementById("theme").value;
  document.body.className = theme;
  initCanvas(); // Refresh particles to match theme colors
}

/* --- BACKEND RESEARCH LOGIC (FIXED) --- */
async function startResearch() {
  const topicInput = document.getElementById("topic");
  const topic = topicInput.value.trim();
  const theme = document.getElementById("theme").value;

  const loadingDiv = document.getElementById("loading");
  const downloadsDiv = document.getElementById("downloads");
  const docxBtn = document.getElementById("docx");
  const pptBtn = document.getElementById("ppt");
  const startBtn = document.getElementById("startBtn");

  if (!topic) {
    alert("Please enter a research topic");
    return;
  }

  // 🔒 Lock UI & Show loader
  startBtn.disabled = true;
  loadingDiv.classList.remove("hidden");
  downloadsDiv.classList.add("hidden"); // Hide previous downloads while new one generates

  try {
    const response = await fetch("http://127.0.0.1:5000/research", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ topic, theme })
    });

    if (!response.ok) {
      throw new Error("Backend error - Make sure your Python server is running!");
    }

    const data = await response.json();

    // Verify backend returned the file paths
    if (!data.docx || !data.ppt) {
      throw new Error("Invalid download response from server");
    }

    // Set the actual download URLs to the buttons
    docxBtn.href = data.docx;
    pptBtn.href = data.ppt;

    // ✅ Hide loader and show downloads
    loadingDiv.classList.add("hidden");
    downloadsDiv.classList.remove("hidden");

  } catch (error) {
    loadingDiv.classList.add("hidden");
    console.error(error);
    alert("Something went wrong. Ensure your Flask app.py is running on port 5000.");
  } finally {
    // 🔓 Unlock UI
    startBtn.disabled = false;
  }
}

window.addEventListener('resize', initCanvas);
initCanvas();
animate();