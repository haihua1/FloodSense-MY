import { Network, Map, History, Smartphone } from "lucide-react";

export function KeyFeaturesSection() {
  const features = [
    {
      icon: Network,
      title: "Random Forest Prediction",
      description: "Move beyond simple \"if-then\" logic. Our AI learns how rainfall and weather conditions combine into near-term flood risk.",
      gradient: "from-blue-500 to-blue-600"
    },
    {
      icon: Map,
      title: "Interactive Risk Heatmaps",
      description: "Integrated with Leaflet.js to show exactly which neighborhoods are at risk.",
      gradient: "from-orange-500 to-orange-600"
    },
    {
      icon: History,
      title: "Historical \"Playback\" Mode",
      description: "A unique feature allowing users to simulate past major floods (e.g., Dec 2021) to see how the AI would have predicted them.",
      gradient: "from-purple-500 to-purple-600"
    },
    {
      icon: Smartphone,
      title: "Responsive Multi-Platform",
      description: "A React web dashboard for city admins and a Flutter mobile app for residents on the go.",
      gradient: "from-green-500 to-green-600"
    }
  ];

  return (
    <section id="features" className="py-20 bg-gray-800">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="text-center mb-16">
          <h2 className="font-['Montserrat'] font-bold text-4xl text-white mb-4">
            Key Features & Benefits
          </h2>
          <p className="font-['Inter'] text-lg text-gray-400 max-w-2xl mx-auto">
            Advanced technology designed to save lives and protect property
          </p>
        </div>

        <div className="grid md:grid-cols-2 gap-8">
          {features.map((feature, index) => {
            const Icon = feature.icon;
            return (
              <div
                key={index}
                className="group bg-gray-900/50 backdrop-blur-sm rounded-2xl p-8 border border-gray-700 hover:border-blue-500/50 transition-all hover:shadow-xl hover:shadow-blue-500/10"
              >
                <div className={`w-16 h-16 bg-gradient-to-br ${feature.gradient} rounded-xl flex items-center justify-center mb-6 group-hover:scale-110 transition-transform shadow-lg`}>
                  <Icon className="w-8 h-8 text-white" />
                </div>

                <h3 className="font-['Montserrat'] font-bold text-2xl text-white mb-4">
                  {feature.title}
                </h3>

                <p className="font-['Inter'] text-gray-400 leading-relaxed">
                  {feature.description}
                </p>
              </div>
            );
          })}
        </div>

        {/* Technical Highlights */}
        <div className="mt-16 bg-gradient-to-br from-[#2E86AB] to-[#1A5276] rounded-2xl p-8 md:p-12 text-white border border-blue-500/20 shadow-xl">
          <div className="grid md:grid-cols-3 gap-8">
            <div className="text-center">
              <div className="font-['Montserrat'] font-bold text-4xl mb-2 text-[#F39C12]">RF</div>
              <div className="font-['Inter'] text-white/80">Random Forest Classification</div>
            </div>
            <div className="text-center">
              <div className="font-['Montserrat'] font-bold text-4xl mb-2 text-[#F39C12]">MAE/RMSE</div>
              <div className="font-['Inter'] text-white/80">Model Performance Metrics</div>
            </div>
            <div className="text-center">
              <div className="font-['Montserrat'] font-bold text-4xl mb-2 text-[#F39C12]">Leaflet.js</div>
              <div className="font-['Inter'] text-white/80">Interactive Mapping</div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
