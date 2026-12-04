import { LandingNavbar } from "@/features/landing/navbar";
import { HeroSection } from "@/features/landing/sections/hero";
import { SponsorsSection } from "@/features/landing/sections/sponsors";
import { BenefitsSection } from "@/features/landing/sections/benefits";
import { FeaturesSection } from "@/features/landing/sections/features";
import { ServicesSection } from "@/features/landing/sections/services";
import { TestimonialSection } from "@/features/landing/sections/testimonial";
import { TeamSection } from "@/features/landing/sections/team";
import { CommunitySection } from "@/features/landing/sections/community";
import { PricingSection } from "@/features/landing/sections/pricing";
import { ContactSection } from "@/features/landing/sections/contact";
import { FAQSection } from "@/features/landing/sections/faq";
import { FooterSection } from "@/features/landing/sections/footer";

export default function Home() {
  return (
    <div className="landing min-h-screen bg-background text-foreground">
      <LandingNavbar />
      <HeroSection />
      <SponsorsSection />
      <BenefitsSection />
      <FeaturesSection />
      <ServicesSection />
      <TestimonialSection />
      <TeamSection />
      <CommunitySection />
      <PricingSection />
      <ContactSection />
      <FAQSection />
      <FooterSection />
    </div>
  );
}
