import { ImageWithFallback } from "./figma/ImageWithFallback";
import { ArrowRight, Download } from "lucide-react";

export function CTASection() {
  const dashboardUrl = "/dashboard";
  const aboutUrl = "/about";

  return (
    <section className="py-20 bg-gradient-to-br from-[#1A5276] via-[#2E86AB] to-[#1A5276] relative overflow-hidden">
      {/* Blueprint Pattern Background */}
      <div
        className="absolute inset-0 opacity-10"
        style={{
          backgroundImage: `
            linear-gradient(white 1px, transparent 1px),
            linear-gradient(90deg, white 1px, transparent 1px)
          `,
          backgroundSize: '50px 50px'
        }}
      />

      {/* Animated glow effect */}
      <div className="absolute top-0 left-1/2 -translate-x-1/2 w-1/2 h-1/2 bg-blue-500/20 blur-3xl rounded-full" />

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 relative">
        <div className="grid lg:grid-cols-2 gap-12 items-center">
          {/* Left Content */}
          <div className="text-white">
            <h2 className="font-['Montserrat'] font-bold text-4xl md:text-5xl mb-6 leading-tight">
              Ready to Experience the Future of Flood Prevention?
            </h2>
            <p className="font-['Inter'] text-xl text-white/90 mb-8 leading-relaxed">
              Join city administrators, emergency responders, and concerned citizens across Malaysia in using AI-powered insights to stay ahead of flash floods.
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
                href={aboutUrl}
                className="bg-white/10 hover:bg-white/20 text-white px-8 py-4 rounded-lg font-['Inter'] font-medium backdrop-blur-sm border border-white/30 transition-all flex items-center justify-center gap-2"
              >
                <Download className="w-5 h-5" />
                Project Details
              </a>
            </div>

            {/* Contact Info */}
            <div className="mt-12 pt-8 border-t border-white/20">
              <p className="font-['Inter'] text-white/80 mb-4">
                For academic inquiries or collaboration opportunities:
              </p>
              <div className="flex flex-col sm:flex-row gap-6">
                <div>
                  <div className="font-['Inter'] font-medium text-white">Email</div>
                  <div className="font-['Inter'] text-white/80">tp070408@mail.apu.edu.my</div>
                </div>
                <div>
                  <div className="font-['Inter'] font-medium text-white">Institution</div>
                  <div className="font-['Inter'] text-white/80">Asia Pacific University</div>
                </div>
              </div>
            </div>
          </div>

          {/* Right Visual - KL Skyline */}
          <div className="relative">
            <div className="rounded-2xl overflow-hidden shadow-2xl ring-1 ring-white/20">
              <ImageWithFallback
                src="https://images.unsplash.com/photo-1593868856534-1c33e9bc12d6?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxLdWFsYSUyMEx1bXB1ciUyMGNpdHlzY2FwZSUyMHNreWxpbmV8ZW58MXx8fHwxNzcxMDcxNDU3fDA&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral"
                alt="Kuala Lumpur cityscape"
                className="w-full h-[400px] object-cover"
              />
            </div>

            {/* Floating Stats Cards */}
            <div className="absolute -bottom-8 -left-8 bg-gray-900/90 backdrop-blur-sm rounded-xl p-4 shadow-xl border border-white/20">
              <div className="font-['Montserrat'] font-bold text-2xl text-[#3498DB]">95%</div>
              <div className="font-['Inter'] text-sm text-gray-300">Prediction Accuracy</div>
            </div>

            <div className="absolute -top-8 -right-8 bg-gradient-to-br from-[#F39C12] to-[#E67E22] rounded-xl p-4 shadow-xl shadow-orange-500/30 text-white">
              <div className="font-['Montserrat'] font-bold text-2xl">Live</div>
              <div className="font-['Inter'] text-sm text-white/90">System Status</div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
