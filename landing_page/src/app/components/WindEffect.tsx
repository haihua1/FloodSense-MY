export function WindEffect() {
  return (
    <div className="fixed inset-0 pointer-events-none z-30 overflow-hidden opacity-20">
      {/* Wind streaks moving across screen */}
      <div className="absolute inset-0">
        {[...Array(8)].map((_, i) => (
          <div
            key={i}
            className="absolute h-px bg-gradient-to-r from-transparent via-white to-transparent"
            style={{
              top: `${Math.random() * 100}%`,
              left: '-100%',
              width: '200px',
              animation: `wind-blow ${3 + Math.random() * 2}s linear infinite`,
              animationDelay: `${Math.random() * 5}s`,
            }}
          />
        ))}
      </div>

      <style>{`
        @keyframes wind-blow {
          0% {
            transform: translateX(0) translateY(0);
            opacity: 0;
          }
          10% {
            opacity: 0.5;
          }
          90% {
            opacity: 0.5;
          }
          100% {
            transform: translateX(calc(100vw + 200px)) translateY(50px);
            opacity: 0;
          }
        }
      `}</style>
    </div>
  );
}
