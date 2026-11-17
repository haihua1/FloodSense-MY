import { Shield, Menu, X } from "lucide-react";
import { useState } from "react";

export function Header() {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const dashboardUrl = "/dashboard";

  return (
    <header className="fixed top-0 w-full bg-gray-900/95 backdrop-blur-md z-50 border-b border-gray-800">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between items-center h-16">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-gradient-to-br from-[#3498DB] to-[#2E86AB] rounded-lg flex items-center justify-center shadow-lg shadow-blue-500/30">
              <Shield className="w-6 h-6 text-white" />
            </div>
            <span className="font-['Montserrat'] font-bold text-xl text-white">
              FloodSense MY
            </span>
          </div>

          {/* Desktop Navigation */}
          <nav className="hidden md:flex items-center gap-8">
            <a href="#features" className="font-['Inter'] text-gray-300 hover:text-[#3498DB] transition-colors">
              Features
            </a>
            <a href="#how-it-works" className="font-['Inter'] text-gray-300 hover:text-[#3498DB] transition-colors">
              How It Works
            </a>
            <a href="#ecosystem" className="font-['Inter'] text-gray-300 hover:text-[#3498DB] transition-colors">
              Ecosystem
            </a>
            <a
              href={dashboardUrl}
              className="bg-gradient-to-r from-[#F39C12] to-[#E67E22] hover:from-[#E67E22] hover:to-[#D35400] text-white px-6 py-2 rounded-lg font-['Inter'] font-medium transition-all shadow-lg shadow-orange-500/30"
            >
              Launch Dashboard
            </a>
          </nav>

          {/* Mobile Menu Button */}
          <button
            className="md:hidden text-gray-300"
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
          >
            {mobileMenuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
          </button>
        </div>

        {/* Mobile Navigation */}
        {mobileMenuOpen && (
          <nav className="md:hidden py-4 border-t border-gray-800">
            <div className="flex flex-col gap-4">
              <a
                href="#features"
                className="font-['Inter'] text-gray-300 hover:text-[#3498DB] transition-colors"
                onClick={() => setMobileMenuOpen(false)}
              >
                Features
              </a>
              <a
                href="#how-it-works"
                className="font-['Inter'] text-gray-300 hover:text-[#3498DB] transition-colors"
                onClick={() => setMobileMenuOpen(false)}
              >
                How It Works
              </a>
              <a
                href="#ecosystem"
                className="font-['Inter'] text-gray-300 hover:text-[#3498DB] transition-colors"
                onClick={() => setMobileMenuOpen(false)}
              >
                Ecosystem
              </a>
              <a
                href={dashboardUrl}
                className="bg-gradient-to-r from-[#F39C12] to-[#E67E22] text-white px-6 py-2 rounded-lg font-['Inter'] font-medium transition-colors shadow-lg shadow-orange-500/30"
              >
                Launch Dashboard
              </a>
            </div>
          </nav>
        )}
      </div>
    </header>
  );
}
