"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Icon } from "@/components/ui/icon";
import {
  Blocks,
  LineChart,
  ShieldCheck,
  Sparkle,
  type LucideIcon,
} from "lucide-react";
import { ScrollReveal, StaggerContainer, StaggerItem } from "../animations";

interface BenefitsProps {
  icon: LucideIcon;
  title: string;
  description: string;
}

const benefitList: BenefitsProps[] = [
  {
    icon: Blocks,
    title: "Context Before Noise",
    description:
      "Map threats to your zones, assets, and services so analysts focus on impact, not volume.",
  },
  {
    icon: LineChart,
    title: "Explainable Prioritization",
    description:
      "Use deterministic relevance and risk models with transparent reasoning for every alert.",
  },
  {
    icon: ShieldCheck,
    title: "Local-First Security AI",
    description:
      "Run LLM, embedding, and classification workloads locally to keep sensitive context in-house.",
  },
  {
    icon: Sparkle,
    title: "Faster Response Cycles",
    description:
      "Move from ingestion to IOC analysis, remediation guidance, and ticket-ready action in one flow.",
  },
];

export const BenefitsSection = () => {
  return (
    <section id="benefits" className="container py-24 sm:py-32">
      <div className="grid lg:grid-cols-2 place-items-center lg:gap-24">
        <div>
          <ScrollReveal direction="left" preset="fade" distance={40}>
            <h2 className="text-lg text-primary mb-2 tracking-wider">Benefits</h2>
          </ScrollReveal>

          <ScrollReveal direction="left" preset="blur" delay={0.1} distance={40}>
            <h2 className="text-3xl md:text-4xl font-bold mb-4">
              Why Security Teams Choose MedShields
            </h2>
          </ScrollReveal>

          <ScrollReveal direction="left" preset="fade" delay={0.2} distance={30}>
            <p className="text-xl text-muted-foreground mb-8">
              MedShields combines architecture profiling, CTI enrichment, and analyst
              workflows into a single platform so SOC teams can triage faster and
              defend with confidence.
            </p>
          </ScrollReveal>
        </div>

        <StaggerContainer className="grid lg:grid-cols-2 gap-4 w-full" stagger={0.1} delay={0.15}>
          {benefitList.map(({ icon, title, description }, index) => (
            <StaggerItem key={title} direction="up" preset="scale" distance={25}>
              <Card
                className="bg-muted/50 dark:bg-card hover:bg-background transition-all delay-75 group/number card-hover"
              >
                <CardHeader>
                  <div className="flex justify-between">
                    <Icon icon={icon} size={32} className="mb-6 text-primary" />
                    <span className="text-5xl text-muted-foreground/15 font-medium transition-all delay-75 group-hover/number:text-muted-foreground/30">
                      0{index + 1}
                    </span>
                  </div>
                  <CardTitle>{title}</CardTitle>
                </CardHeader>
                <CardContent className="text-muted-foreground">
                  {description}
                </CardContent>
              </Card>
            </StaggerItem>
          ))}
        </StaggerContainer>
      </div>
    </section>
  );
};
