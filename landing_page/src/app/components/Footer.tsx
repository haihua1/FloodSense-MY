import { Shield, Github, Linkedin, Mail } from "lucide-react";

export function Footer() {
  return (
    <footer className="bg-black text-white py-12 border-t border-gray-800">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="grid md:grid-cols-4 gap-8 mb-8">
          {/* Brand */}
          <div className="md:col-span-2">
            <div className="flex items-center gap-3 mb-4">
              <div className="w-10 h-10 bg-gradient-to-br from-[#3498DB] to-[#2E86AB] rounded-lg flex items-center justify-center shadow-lg shadow-blue-500/30">
                <Shield className="w-6 h-6 text-white" />
              </div>
              <span className="font-['Montserrat'] font-bold text-xl">
                FloodSense MY
              </span>
            </div>
            <p className="font-['Inter'] text-gray-400 max-w-md mb-4">
              AI-powered flash flood prediction system using weather-driven machine learning to protect Malaysian communities with real-time risk insights.
            </p>
            <div className="flex gap-4">
              <a href="#" className="w-10 h-10 bg-white/10 hover:bg-white/20 rounded-lg flex items-center justify-center transition-colors border border-white/10">
                <Github className="w-5 h-5" />
              </a>
              <a href="#" className="w-10 h-10 bg-white/10 hover:bg-white/20 rounded-lg flex items-center justify-center transition-colors border border-white/10">
                <Linkedin className="w-5 h-5" />
              </a>
              <a href="#" className="w-10 h-10 bg-white/10 hover:bg-white/20 rounded-lg flex items-center justify-center transition-colors border border-white/10">
                <Mail className="w-5 h-5" />
              </a>
            </div>
          </div>

          {/* Quick Links */}
          <div>
            <h3 className="font-['Montserrat'] font-bold text-lg mb-4">Quick Links</h3>
            <ul className="space-y-2 font-['Inter']">
              <li>
                <a href="#features" className="text-gray-400 hover:text-[#3498DB] transition-colors">
                  Features
                </a>
              </li>
              <li>
                <a href="#how-it-works" className="text-gray-400 hover:text-[#3498DB] transition-colors">
                  How It Works
                </a>
              </li>
              <li>
                <a href="#ecosystem" className="text-gray-400 hover:text-[#3498DB] transition-colors">
                  Ecosystem
                </a>
              </li>
              <li>
                <a href="/dashboard" className="text-gray-400 hover:text-[#3498DB] transition-colors">
                  Dashboard
                </a>
              </li>
            </ul>
          </div>

          {/* Resources */}
          <div>
            <h3 className="font-['Montserrat'] font-bold text-lg mb-4">Resources</h3>
            <ul className="space-y-2 font-['Inter']">
              <li>
                <a href="/predict" className="text-gray-400 hover:text-[#3498DB] transition-colors">
                  Live Prediction
                </a>
              </li>
              <li>
                <a href="/docs" className="text-gray-400 hover:text-[#3498DB] transition-colors">
                  API Documentation
                </a>
              </li>
              <li>
                <a href="/explorer" className="text-gray-400 hover:text-[#3498DB] transition-colors">
                  Historical Data
                </a>
              </li>
              <li>
                <a href="/about" className="text-gray-400 hover:text-[#3498DB] transition-colors">
                  Contact Us
                </a>
              </li>
            </ul>
          </div>
        </div>

        {/* Bottom Bar */}
        <div className="pt-8 border-t border-gray-800">
          <div className="flex flex-col md:flex-row justify-between items-center gap-4">
            <p className="font-['Inter'] text-gray-400 text-sm">
              © 2026 FloodSense MY. Final Year Project - AI-Based Flash Flood Prediction.
            </p>
            <div className="flex gap-6 font-['Inter'] text-sm">
              <a href="#" className="text-gray-400 hover:text-[#3498DB] transition-colors">
                Privacy Policy
              </a>
              <a href="#" className="text-gray-400 hover:text-[#3498DB] transition-colors">
                Terms of Service
              </a>
            </div>
          </div>
        </div>
      </div>
    </footer>
  );
}
