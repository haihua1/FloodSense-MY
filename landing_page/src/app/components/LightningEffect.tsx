import { useEffect, useState } from "react";

export function LightningEffect() {
  const [flash, setFlash] = useState(false);
  const [flashIntensity, setFlashIntensity] = useState(0.2);

  useEffect(() => {
    const triggerLightning = () => {
      // Random intensity for variety
      const intensity = Math.random() * 0.15 + 0.15; // 0.15 to 0.3
      setFlashIntensity(intensity);
      
      // First flash
      setFlash(true);
      
      setTimeout(() => {
        setFlash(false);
        
        // Sometimes add a second flash (30% chance)
        if (Math.random() > 0.7) {
          setTimeout(() => {
            setFlash(true);
            setTimeout(() => {
              setFlash(false);
            }, 80);
          }, 120);
        }
      }, 150);
    };

    // Trigger lightning at random intervals (5-12 seconds)
    const scheduleLightning = () => {
      const delay = Math.random() * 7000 + 5000;
      setTimeout(() => {
        triggerLightning();
        scheduleLightning();
      }, delay);
    };

    scheduleLightning();
  }, []);

  return (
    <div
      className={`fixed inset-0 pointer-events-none z-40 transition-opacity duration-150 ${
        flash ? "opacity-100" : "opacity-0"
      }`}
      style={{
        background: `linear-gradient(to bottom, rgba(135, 206, 250, ${flashIntensity}), rgba(100, 150, 200, ${flashIntensity * 0.6}) 30%, rgba(70, 100, 150, ${flashIntensity * 0.3}) 60%, transparent 100%)`,
      }}
    />
  );
}
