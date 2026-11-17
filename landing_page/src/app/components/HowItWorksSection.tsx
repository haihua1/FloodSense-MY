import { Database, TrendingUp, Bell } from "lucide-react";
import { ImageWithFallback } from "./figma/ImageWithFallback";

export function HowItWorksSection() {
  const steps = [
    {
      number: "01",
      title: "Ingest",
      description: "The system pulls historical or real-time rainfall data from Malaysian weather stations.",
      icon: Database,
      image: "https://images.unsplash.com/photo-1598287504038-11135345fb14?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHx3ZWF0aGVyJTIwc3RhdGlvbiUyMHJhaW4lMjBnYXVnZSUyMGVxdWlwbWVudHxlbnwxfHx8fDE3NzEwNzE0NTd8MA&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral"
    },
    {
      number: "02",
      title: "Analyze",
      description: "The AI model processes \"Lag Features\" (rainfall trends) to calculate the probability of a threshold breach.",
      icon: TrendingUp,
      image: "https://images.unsplash.com/photo-1762279388979-6a430989284c?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxkYXRhJTIwdmlzdWFsaXphdGlvbiUyMG5ldHdvcmslMjB0ZWNobm9sb2d5fGVufDF8fHx8MTc3MTA3MTQ2MXww&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral"
    },
    {
      number: "03",
      title: "Alert",
      description: "The dashboard updates instantly, visualizing risk levels on an interactive Mapbox interface.",
      icon: Bell,
      image: "https://images.unsplash.com/photo-1643446950085-d5cfdba8cfdf?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxlbWVyZ2VuY3klMjBhbGVydCUyMG1vYmlsZSUyMHBob25lJTIwbm90aWZpY2F0aW9ufGVufDF8fHx8MTc3MTA3MTQ1OHww&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral"
    }
  ];

  return (
    <section id="how-it-works" className="py-20 bg-gray-900">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="text-center mb-16">
          <h2 className="font-['Montserrat'] font-bold text-4xl text-white mb-4">
            How It Works
          </h2>
          <p className="font-['Inter'] text-lg text-gray-400 max-w-2xl mx-auto">
            A simple 3-step process that transforms raw data into actionable insights
          </p>
        </div>

        <div className="grid md:grid-cols-3 gap-8">
          {steps.map((step, index) => {
            const Icon = step.icon;
            return (
              <div key={index} className="relative">
                {/* Connecting Line */}
                {index < steps.length - 1 && (
                  <div className="hidden md:block absolute top-20 left-[60%] w-full h-0.5 bg-gradient-to-r from-[#F39C12] to-[#F39C12]/20 z-0" />
                )}

                <div className="bg-gray-800/50 backdrop-blur-sm rounded-2xl p-6 shadow-lg hover:shadow-xl hover:shadow-blue-500/10 transition-all border border-gray-700 hover:border-blue-500/30 relative z-10">
                  {/* Number Badge */}
                  <div className="absolute -top-4 -left-4 w-12 h-12 bg-gradient-to-br from-[#F39C12] to-[#E67E22] rounded-full flex items-center justify-center shadow-lg shadow-orange-500/30">
                    <span className="font-['Montserrat'] font-bold text-white text-lg">
                      {step.number}
                    </span>
                  </div>

                  {/* Image */}
                  <div className="rounded-xl overflow-hidden mb-6 mt-4 ring-1 ring-white/10">
                    <ImageWithFallback
                      src={step.image}
                      alt={step.title}
                      className="w-full h-48 object-cover"
                    />
                  </div>

                  {/* Icon and Title */}
                  <div className="flex items-center gap-3 mb-4">
                    <div className="w-12 h-12 bg-blue-500/20 rounded-lg flex items-center justify-center border border-blue-500/30">
                      <Icon className="w-6 h-6 text-[#3498DB]" />
                    </div>
                    <h3 className="font-['Montserrat'] font-bold text-xl text-white">
                      {step.title}
                    </h3>
                  </div>

                  {/* Description */}
                  <p className="font-['Inter'] text-gray-400 leading-relaxed">
                    {step.description}
                  </p>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
