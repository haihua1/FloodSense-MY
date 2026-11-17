export function StormClouds() {
  return (
    <div className="fixed inset-0 pointer-events-none z-10 overflow-hidden">
      {/* Animated dark clouds */}
      <div className="absolute top-0 left-0 w-full h-64 opacity-40">
        {/* Cloud 1 */}
        <div
          className="absolute top-0 w-96 h-32 bg-gradient-to-b from-gray-900 via-gray-800 to-transparent rounded-full blur-3xl animate-cloud-1"
          style={{ left: '-10%' }}
        />
        
        {/* Cloud 2 */}
        <div
          className="absolute top-10 w-80 h-28 bg-gradient-to-b from-gray-800 via-gray-700 to-transparent rounded-full blur-3xl animate-cloud-2"
          style={{ left: '20%' }}
        />
        
        {/* Cloud 3 */}
        <div
          className="absolute top-5 w-[500px] h-36 bg-gradient-to-b from-gray-900 via-gray-800 to-transparent rounded-full blur-3xl animate-cloud-3"
          style={{ left: '50%' }}
        />
        
        {/* Cloud 4 */}
        <div
          className="absolute top-8 w-72 h-24 bg-gradient-to-b from-gray-800 via-gray-700 to-transparent rounded-full blur-3xl animate-cloud-4"
          style={{ left: '80%' }}
        />
      </div>

      {/* CSS Animation styles */}
      <style>{`
        @keyframes cloud-drift-1 {
          0%, 100% { transform: translateX(0) translateY(0); }
          50% { transform: translateX(100px) translateY(-10px); }
        }
        
        @keyframes cloud-drift-2 {
          0%, 100% { transform: translateX(0) translateY(0); }
          50% { transform: translateX(-80px) translateY(5px); }
        }
        
        @keyframes cloud-drift-3 {
          0%, 100% { transform: translateX(0) translateY(0); }
          50% { transform: translateX(60px) translateY(-8px); }
        }
        
        @keyframes cloud-drift-4 {
          0%, 100% { transform: translateX(0) translateY(0); }
          50% { transform: translateX(-100px) translateY(8px); }
        }
        
        .animate-cloud-1 {
          animation: cloud-drift-1 40s ease-in-out infinite;
        }
        
        .animate-cloud-2 {
          animation: cloud-drift-2 35s ease-in-out infinite;
        }
        
        .animate-cloud-3 {
          animation: cloud-drift-3 45s ease-in-out infinite;
        }
        
        .animate-cloud-4 {
          animation: cloud-drift-4 38s ease-in-out infinite;
        }
      `}</style>
    </div>
  );
}
