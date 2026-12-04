"use client";

import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { ScrollReveal, StaggerContainer, StaggerItem } from "../animations";

enum ProService {
  YES = 1,
  NO = 0,
}

interface ServiceProps {
  title: string;
  pro: ProService;
  description: string;
}

const serviceList: ServiceProps[] = [
  {
    title: "Architecture Intake Pipeline",
    description:
      "Validate and process infrastructure documents into structured security context.",
    pro: 0,
  },
  {
    title: "Threat Feed Operations",
    description:
      "Ingest CTI from KEV, EPSS, NVD, and RSS with deduplication and quality gates.",
    pro: 0,
  },
  {
    title: "Analyst Investigation Workspace",
    description:
      "Explore threats, IOCs, CVEs, and architecture matches in one role-based dashboard.",
    pro: 0,
  },
  {
    title: "Automated Escalation Workflows",
    description:
      "Convert high-priority findings into remediation and ticketing actions for response teams.",
    pro: 1,
  },
];

export const ServicesSection = () => {
  return (
    <section id="services" className="container py-24 sm:py-32">
      <ScrollReveal preset="blur" direction="up" distance={20}>
        <h2 className="text-lg text-primary text-center mb-2 tracking-wider">
          Workflows
        </h2>
      </ScrollReveal>

      <ScrollReveal preset="blur" direction="up" delay={0.08} distance={25}>
        <h2 className="text-3xl md:text-4xl text-center font-bold mb-4">
          Operational Capabilities
        </h2>
      </ScrollReveal>

      <ScrollReveal preset="fade" direction="up" delay={0.15} distance={20}>
        <h3 className="md:w-2/3 mx-auto text-xl text-center text-muted-foreground mb-8">
          MedShields combines data ingestion, analysis, and response orchestration so
          teams can move from detection to action with less friction.
        </h3>
      </ScrollReveal>

      <StaggerContainer
        className="grid sm:grid-cols-2 lg:grid-cols-2 gap-4 w-full lg:w-[60%] mx-auto"
        stagger={0.12}
        delay={0.1}
      >
        {serviceList.map(({ title, description, pro }) => (
          <StaggerItem key={title} direction="up" preset="scale" distance={25}>
            <Card
              className="bg-muted/60 dark:bg-card h-full relative card-hover"
            >
              <CardHeader>
                <CardTitle>{title}</CardTitle>
                <CardDescription>{description}</CardDescription>
              </CardHeader>
              <Badge
                data-pro={ProService.YES === pro}
                variant="secondary"
                className="absolute -top-2 -right-3 data-[pro=false]:hidden"
              >
                ADVANCED
              </Badge>
            </Card>
          </StaggerItem>
        ))}
      </StaggerContainer>
    </section>
  );
};
