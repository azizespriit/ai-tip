"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Icon } from "@/components/ui/icon";
import {
  TabletSmartphone,
  BadgeCheck,
  Goal,
  PictureInPicture,
  MousePointerClick,
  Newspaper,
  type LucideIcon,
} from "lucide-react";
import { ScrollReveal, StaggerContainer, StaggerItem } from "../animations";

interface FeaturesProps {
  icon: LucideIcon;
  title: string;
  description: string;
}

const featureList: FeaturesProps[] = [
  {
    icon: TabletSmartphone,
    title: "Architecture Profiling",
    description:
      "Upload PDF, DOCX, or TXT and extract structured zones, assets, and services automatically.",
  },
  {
    icon: BadgeCheck,
    title: "RAG Chat Assistant",
    description:
      "Ask architecture-aware questions with multi-turn chat, source attribution, and SSE streaming.",
  },
  {
    icon: Goal,
    title: "5-Stage CTI Pipeline",
    description:
      "Fetch, clean, extract, enrich, and embed threat intelligence from trusted external sources.",
  },
  {
    icon: PictureInPicture,
    title: "IOC and Entity Extraction",
    description:
      "Combine regex-first IOC extraction with SecureBERT NER and mDeBERTa classification.",
  },
  {
    icon: MousePointerClick,
    title: "Severity-Driven Decisions",
    description:
      "Prioritize incidents with deterministic relevance and risk scoring aligned to your environment.",
  },
  {
    icon: Newspaper,
    title: "Actionable Outputs",
    description:
      "Generate analyst-ready remediation guidance and operational tickets for rapid response.",
  },
];

export const FeaturesSection = () => {
  return (
    <section id="features" className="container py-24 sm:py-32 cyber-grid">
      <ScrollReveal preset="blur" direction="up" distance={20}>
        <h2 className="text-lg text-primary text-center mb-2 tracking-wider">
          Features
        </h2>
      </ScrollReveal>

      <ScrollReveal preset="blur" direction="up" delay={0.08} distance={25}>
        <h2 className="text-3xl md:text-4xl text-center font-bold mb-4">
          Built for Real SOC Workflows
        </h2>
      </ScrollReveal>

      <ScrollReveal preset="fade" direction="up" delay={0.15} distance={20}>
        <h3 className="md:w-2/3 mx-auto text-xl text-center text-muted-foreground mb-8">
          From architecture ingestion to contextual threat analysis, MedShields gives
          teams a single workflow to investigate, prioritize, and respond.
        </h3>
      </ScrollReveal>

      <StaggerContainer className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4" stagger={0.09} delay={0.1}>
        {featureList.map(({ icon, title, description }) => (
          <StaggerItem key={title} direction="up" preset="scale" distance={30}>
            <Card className="h-full bg-background border-0 shadow-none card-hover">
              <CardHeader className="flex justify-center items-center">
                <div className="bg-primary/20 p-2 rounded-full ring-8 ring-primary/10 mb-4 float-glow">
                  <Icon icon={icon} size={24} className="text-primary" />
                </div>
                <CardTitle>{title}</CardTitle>
              </CardHeader>
              <CardContent className="text-muted-foreground text-center">
                {description}
              </CardContent>
            </Card>
          </StaggerItem>
        ))}
      </StaggerContainer>
    </section>
  );
};
