import { useEffect, useRef } from "react";

export function RainEffect() {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    // Set canvas size
    const resizeCanvas = () => {
      canvas.width = window.innerWidth;
      canvas.height = window.innerHeight;
    };
    resizeCanvas();
    window.addEventListener("resize", resizeCanvas);

    // Rain drops array with different types
    const drops: Array<{
      x: number;
      y: number;
      speed: number;
      length: number;
      opacity: number;
      thickness: number;
    }> = [];

    const splashes: Array<{
      x: number;
      y: number;
      radius: number;
      life: number;
      maxLife: number;
    }> = [];

    // Create initial drops with variety
    for (let i = 0; i < 150; i++) {
      drops.push({
        x: Math.random() * canvas.width,
        y: Math.random() * canvas.height,
        speed: Math.random() * 8 + 4, // Faster rain
        length: Math.random() * 30 + 15, // Longer streaks
        opacity: Math.random() * 0.4 + 0.4, // More visible
        thickness: Math.random() * 1.5 + 0.5 // Varied thickness
      });
    }

    // Animation loop
    function animate() {
      if (!ctx || !canvas) return;
      
      ctx.clearRect(0, 0, canvas.width, canvas.height);

      // Draw rain drops
      drops.forEach((drop) => {
        // Main rain streak
        const gradient = ctx.createLinearGradient(drop.x, drop.y, drop.x, drop.y + drop.length);
        gradient.addColorStop(0, `rgba(174, 194, 224, ${drop.opacity * 0.1})`);
        gradient.addColorStop(0.5, `rgba(174, 194, 224, ${drop.opacity})`);
        gradient.addColorStop(1, `rgba(174, 194, 224, ${drop.opacity * 0.1})`);
        
        ctx.beginPath();
        ctx.moveTo(drop.x, drop.y);
        ctx.lineTo(drop.x - 2, drop.y + drop.length); // Slight angle
        ctx.strokeStyle = gradient;
        ctx.lineWidth = drop.thickness;
        ctx.stroke();

        // Add motion blur effect for faster drops
        if (drop.speed > 8) {
          ctx.beginPath();
          ctx.moveTo(drop.x, drop.y);
          ctx.lineTo(drop.x - 1, drop.y + drop.length / 2);
          ctx.strokeStyle = `rgba(174, 194, 224, ${drop.opacity * 0.3})`;
          ctx.lineWidth = drop.thickness * 0.5;
          ctx.stroke();
        }

        drop.y += drop.speed;

        // Create splash when drop hits bottom
        if (drop.y > canvas.height) {
          // Random chance to create splash
          if (Math.random() > 0.7) {
            splashes.push({
              x: drop.x,
              y: canvas.height,
              radius: 0,
              life: 0,
              maxLife: 15
            });
          }
          
          drop.y = -drop.length;
          drop.x = Math.random() * canvas.width;
        }
      });

      // Draw splashes
      splashes.forEach((splash, index) => {
        splash.life++;
        splash.radius = splash.life * 0.5;
        
        const alpha = (1 - splash.life / splash.maxLife) * 0.4;
        
        ctx.beginPath();
        ctx.arc(splash.x, splash.y, splash.radius, 0, Math.PI * 2);
        ctx.strokeStyle = `rgba(174, 194, 224, ${alpha})`;
        ctx.lineWidth = 1;
        ctx.stroke();
        
        // Remove dead splashes
        if (splash.life >= splash.maxLife) {
          splashes.splice(index, 1);
        }
      });

      requestAnimationFrame(animate);
    }

    animate();

    return () => {
      window.removeEventListener("resize", resizeCanvas);
    };
  }, []);

  return (
    <canvas
      ref={canvasRef}
      className="fixed inset-0 pointer-events-none z-50 opacity-70"
      style={{ mixBlendMode: "screen" }}
    />
  );
}
