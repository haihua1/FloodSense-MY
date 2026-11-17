import { ImageWithFallback } from "./figma/ImageWithFallback";
import { ArrowRight, Play, CloudRain } from "lucide-react";

export function HeroSection() {
  const dashboardUrl = "/dashboard";
  const explorerUrl = "/explorer";

  return (
    <section className="pt-24 pb-16 bg-gradient-to-b from-gray-900 via-gray-800 to-gray-900 relative overflow-hidden">
      {/* Blueprint Pattern Background */}
      <div
        className="absolute inset-0 opacity-5"
        style={{
          backgroundImage: `
            linear-gradient(rgba(52, 152, 219, 0.3) 1px, transparent 1px),
            linear-gradient(90deg, rgba(52, 152, 219, 0.3) 1px, transparent 1px)
          `,
          backgroundSize: '50px 50px'
        }}
      />

      {/* Animated lightning effect */}
      <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-transparent via-blue-500 to-transparent opacity-30 animate-pulse" />

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 relative">
        <div className="grid lg:grid-cols-2 gap-12 items-center">
          {/* Left Content */}
          <div>
            <div className="inline-flex items-center gap-2 bg-blue-500/20 text-blue-300 px-4 py-2 rounded-full mb-6 border border-blue-500/30 backdrop-blur-sm">
              <CloudRain className="w-4 h-4" />
              <span className="font-['Inter'] font-medium">AI-Powered Prediction System</span>
            </div>

            <h1 className="font-['Montserrat'] font-bold text-4xl sm:text-5xl lg:text-6xl text-white leading-tight mb-6">
              Predicting the Future,{" "}
              <span className="text-transparent bg-clip-text bg-gradient-to-r from-[#3498DB] to-[#2E86AB]">
                Protecting the Present
              </span>
            </h1>

            <p className="font-['Inter'] text-lg sm:text-xl text-gray-300 mb-8 leading-relaxed">
              Leveraging historical rainfall data and a machine learning prediction pipeline to provide Malaysia with localized, real-time flood risk insights.
            </p>

            <div className="flex flex-col sm:flex-row gap-4">
              <a
                href={dashboardUrl}
                className="bg-gradient-to-r from-[#F39C12] to-[#E67E22] hover:from-[#E67E22] hover:to-[#D35400] text-white px-8 py-4 rounded-lg font-['Inter'] font-medium transition-all hover:shadow-xl shadow-lg shadow-orange-500/30 flex items-center justify-center gap-2 group"
              >
                Launch Dashboard
                <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
              </a>
              <a
                href={explorerUrl}
                className="bg-white/10 hover:bg-white/20 text-white px-8 py-4 rounded-lg font-['Inter'] font-medium border border-white/20 backdrop-blur-sm transition-all flex items-center justify-center gap-2"
              >
                <Play className="w-5 h-5" />
                View Historical Analysis
              </a>
            </div>

            {/* Stats */}
            <div className="grid grid-cols-3 gap-6 mt-12 pt-12 border-t border-gray-700">
              <div>
                <div className="font-['Montserrat'] font-bold text-3xl text-[#3498DB]">25+</div>
                <div className="font-['Inter'] text-sm text-gray-400 mt-1">Years of Data</div>
              </div>
              <div>
                <div className="font-['Montserrat'] font-bold text-3xl text-[#3498DB]">6hrs</div>
                <div className="font-['Inter'] text-sm text-gray-400 mt-1">Prediction Window</div>
              </div>
              <div>
                <div className="font-['Montserrat'] font-bold text-3xl text-[#3498DB]">3hr</div>
                <div className="font-['Inter'] text-sm text-gray-400 mt-1">Analysis Period</div>
              </div>
            </div>
          </div>

          {/* Right Visual - Split Screen */}
          <div className="grid grid-cols-2 gap-4">
            <div className="relative rounded-2xl overflow-hidden shadow-2xl shadow-black/50 ring-1 ring-white/10">
              <ImageWithFallback
                src="https://images.unsplash.com/photo-1670163843568-03f7ba2ea6ef?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxNYWxheXNpYSUyMHN0cmVldCUyMGZsb29kaW5nJTIwcmFpbiUyMHVyYmFufGVufDF8fHx8MTc3MTA3MTQ1Nnww&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral"
                alt="Malaysian street flooding"
                className="w-full h-[400px] object-cover"
              />
              <div className="absolute inset-0 bg-gradient-to-t from-black/80 to-transparent" />
              <div className="absolute bottom-4 left-4 right-4">
                <div className="font-['Inter'] text-white text-sm font-medium">Current Situation</div>
                <div className="font-['Inter'] text-white/80 text-xs mt-1">Flash floods in urban areas</div>
              </div>
            </div>

            <div className="relative rounded-2xl overflow-hidden shadow-2xl shadow-black/50 ring-1 ring-blue-500/30">
              <ImageWithFallback
                src="https://images.unsplash.com/photo-1640696085101-12085802bcf3?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxkaWdpdGFsJTIwaGVhdG1hcCUyMHRlY2hub2xvZ3klMjB2aXN1YWxpemF0aW9ufGVufDF8fHx8MTc3MTA3MTQ1Nnww&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral"
                alt="Digital heatmap visualization"
                className="w-full h-[400px] object-cover"
              />
              <div className="absolute inset-0 bg-gradient-to-t from-blue-900/80 to-transparent" />
              <div className="absolute bottom-4 left-4 right-4">
                <div className="font-['Inter'] text-white text-sm font-medium">AI Solution</div>
                <div className="font-['Inter'] text-white/80 text-xs mt-1">Real-time risk heatmaps</div>
              </div>
              <div className="absolute top-4 right-4 bg-red-500 text-white px-3 py-1 rounded-full text-xs font-['Inter'] font-medium animate-pulse shadow-lg shadow-red-500/50">
                HIGH RISK
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
