import { HeroSection } from "./components/HeroSection";
import { ProblemSolutionSection } from "./components/ProblemSolutionSection";
import { HowItWorksSection } from "./components/HowItWorksSection";
import { KeyFeaturesSection } from "./components/KeyFeaturesSection";
import { MultiRoleEcosystem } from "./components/MultiRoleEcosystem";
import { CTASection } from "./components/CTASection";
import { Header } from "./components/Header";
import { Footer } from "./components/Footer";
import { RainEffect } from "./components/RainEffect";
import { LightningEffect } from "./components/LightningEffect";
import { StormClouds } from "./components/StormClouds";
import { WindEffect } from "./components/WindEffect";

export default function App() {
  return (
    <div className="min-h-screen bg-gray-900">
      {/* Weather Effects Layer */}
      <StormClouds />
      <WindEffect />
      <LightningEffect />
      <RainEffect />
      
      <Header />
      <main>
        <HeroSection />
        <ProblemSolutionSection />
        <HowItWorksSection />
        <KeyFeaturesSection />
        <MultiRoleEcosystem />
        <CTASection />
      </main>
      <Footer />
    </div>
  );
}
