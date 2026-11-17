import { AlertTriangle, Brain, MapPin, Clock } from "lucide-react";

export function ProblemSolutionSection() {
  return (
    <section className="py-20 bg-gray-800">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="grid lg:grid-cols-2 gap-16">
          {/* The Challenge */}
          <div className="bg-gray-900/50 backdrop-blur-sm rounded-2xl p-8 border border-gray-700">
            <div className="flex items-center gap-3 mb-6">
              <div className="w-12 h-12 bg-red-500/20 rounded-lg flex items-center justify-center border border-red-500/30">
                <AlertTriangle className="w-6 h-6 text-red-400" />
              </div>
              <h2 className="font-['Montserrat'] font-bold text-3xl text-white">
                The Challenge
              </h2>
            </div>

            <p className="font-['Inter'] text-lg text-gray-300 leading-relaxed mb-6">
              Flash floods in Malaysia occur in under <span className="font-semibold text-red-400">6 hours</span>, leaving residents and authorities zero time to react. Traditional river monitoring is too slow for urban drainage spikes.
            </p>

            <div className="space-y-4">
              <div className="flex gap-4 items-start">
                <div className="w-2 h-2 bg-red-500 rounded-full mt-2 flex-shrink-0" />
                <div>
                  <div className="font-['Inter'] font-medium text-white">Rapid Onset</div>
                  <div className="font-['Inter'] text-sm text-gray-400">Floods develop faster than traditional warning systems can detect</div>
                </div>
              </div>
              <div className="flex gap-4 items-start">
                <div className="w-2 h-2 bg-red-500 rounded-full mt-2 flex-shrink-0" />
                <div>
                  <div className="font-['Inter'] font-medium text-white">Urban Vulnerability</div>
                  <div className="font-['Inter'] text-sm text-gray-400">Dense populations in Klang Valley face extreme risk</div>
                </div>
              </div>
              <div className="flex gap-4 items-start">
                <div className="w-2 h-2 bg-red-500 rounded-full mt-2 flex-shrink-0" />
                <div>
                  <div className="font-['Inter'] font-medium text-white">Outdated Monitoring</div>
                  <div className="font-['Inter'] text-sm text-gray-400">River gauges miss localized urban drainage issues</div>
                </div>
              </div>
            </div>
          </div>

          {/* The Solution */}
          <div className="bg-gradient-to-br from-[#2E86AB] to-[#1A5276] rounded-2xl p-8 text-white shadow-xl border border-blue-500/20">
            <h2 className="font-['Montserrat'] font-bold text-3xl mb-6">
              The Solution
            </h2>

            <h3 className="font-['Montserrat'] font-bold text-2xl mb-4 text-[#F39C12]">
              AI-Based Flash Flood Predictor
            </h3>

            <div className="space-y-6">
              <div className="flex gap-4">
                <div className="w-12 h-12 bg-white/10 rounded-lg flex items-center justify-center flex-shrink-0 border border-white/20">
                  <Brain className="w-6 h-6 text-[#F39C12]" />
                </div>
                <div>
                  <div className="font-['Inter'] font-semibold text-lg mb-1">Data-Driven</div>
                  <div className="font-['Inter'] text-white/80">
                    Analyzes 25+ years of Malaysian weather patterns
                  </div>
                </div>
              </div>

              <div className="flex gap-4">
                <div className="w-12 h-12 bg-white/10 rounded-lg flex items-center justify-center flex-shrink-0 border border-white/20">
                  <Clock className="w-6 h-6 text-[#F39C12]" />
                </div>
                <div>
                  <div className="font-['Inter'] font-semibold text-lg mb-1">Time-Series Intelligence</div>
                  <div className="font-['Inter'] text-white/80">
                    Uses LSTM models to understand how rainfall intensity over the last 3 hours leads to immediate flood risks
                  </div>
                </div>
              </div>

              <div className="flex gap-4">
                <div className="w-12 h-12 bg-white/10 rounded-lg flex items-center justify-center flex-shrink-0 border border-white/20">
                  <MapPin className="w-6 h-6 text-[#F39C12]" />
                </div>
                <div>
                  <div className="font-['Inter'] font-semibold text-lg mb-1">Localized Accuracy</div>
                  <div className="font-['Inter'] text-white/80">
                    Focuses on high-risk urban "hotspots" like the Klang Valley
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
