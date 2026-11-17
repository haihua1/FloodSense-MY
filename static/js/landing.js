const canvas = document.getElementById("bg-canvas");
const reveals = document.querySelectorAll(".reveal");
const revealOnLoad = document.querySelectorAll(".reveal-on-load");

if (canvas) {
    const ctx = canvas.getContext("2d");
    const particles = Array.from({ length: 70 }, () => ({
        x: Math.random(),
        y: Math.random(),
        length: Math.random() * 24 + 12,
        speed: Math.random() * 0.004 + 0.002,
        alpha: Math.random() * 0.35 + 0.08,
    }));

    const resize = () => {
        canvas.width = window.innerWidth;
        canvas.height = window.innerHeight;
    };

    const draw = () => {
        if (!ctx) {
            return;
        }

        ctx.clearRect(0, 0, canvas.width, canvas.height);
        particles.forEach((particle) => {
            const x = particle.x * canvas.width;
            const y = particle.y * canvas.height;
            ctx.strokeStyle = `rgba(169, 199, 255, ${particle.alpha})`;
            ctx.lineWidth = 1;
            ctx.beginPath();
            ctx.moveTo(x, y);
            ctx.lineTo(x - 2, y + particle.length);
            ctx.stroke();

            particle.y += particle.speed;
            if (particle.y > 1.05) {
                particle.y = -0.05;
                particle.x = Math.random();
            }
        });

        requestAnimationFrame(draw);
    };

    resize();
    draw();
    window.addEventListener("resize", resize);
}

if (revealOnLoad.length) {
    window.requestAnimationFrame(() => {
        revealOnLoad.forEach((node) => node.classList.add("active"));
    });
}

if (reveals.length) {
    const observer = new IntersectionObserver((entries) => {
        entries.forEach((entry) => {
            if (entry.isIntersecting) {
                entry.target.classList.add("active");
                observer.unobserve(entry.target);
            }
        });
    }, { threshold: 0.18 });

    reveals.forEach((node) => observer.observe(node));
}
