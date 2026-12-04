"use client";

import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Check } from "lucide-react";
import { ScrollReveal, StaggerContainer, StaggerItem } from "../animations";

enum PopularPlan {
  NO = 0,
  YES = 1,
}

interface PlanProps {
  title: string;
  popular: PopularPlan;
  price: number;
  description: string;
  buttonText: string;
  benefitList: string[];
}

const plans: PlanProps[] = [
  {
    title: "Community Lab",
    popular: 0,
    price: 0,
    description:
      "For student projects and small teams validating architecture-aware CTI workflows.",
    buttonText: "Start Free",
    benefitList: [
      "1 workspace",
      "Architecture upload and profile extraction",
      "CTI feed visibility",
      "Basic chatbot sessions",
      "Community support",
    ],
  },
  {
    title: "SOC Pilot",
    popular: 1,
    price: 49,
    description:
      "For operational teams needing deeper analysis, dashboards, and response coordination.",
    buttonText: "Start Pilot",
    benefitList: [
      "Up to 10 analysts",
      "Expanded CTI ingestion and filters",
      "IOC explorer and detailed threat views",
      "Priority remediation workflows",
      "Priority support",
    ],
  },
  {
    title: "Enterprise",
    popular: 0,
    price: 149,
    description:
      "For larger organizations requiring governance, integrations, and team-wide visibility.",
    buttonText: "Contact Sales",
    benefitList: [
      "Unlimited analyst seats",
      "Advanced governance controls",
      "Integration and automation support",
      "Dedicated onboarding",
      "SLA-backed assistance",
    ],
  },
];

export const PricingSection = () => {
  return (
    <section className="container py-24 sm:py-32">
      <ScrollReveal preset="blur" direction="up" distance={20}>
        <h2 className="text-lg text-primary text-center mb-2 tracking-wider">
          Pricing
        </h2>
      </ScrollReveal>

      <ScrollReveal preset="blur" direction="up" delay={0.08} distance={25}>
        <h2 className="text-3xl md:text-4xl text-center font-bold mb-4">
          Plans for Security Teams at Any Stage
        </h2>
      </ScrollReveal>

      <ScrollReveal preset="fade" direction="up" delay={0.15} distance={20}>
        <h3 className="md:w-2/3 mx-auto text-xl text-center text-muted-foreground pb-14">
          Start with a lightweight lab setup, then scale to full SOC operations as
          your threat detection and response maturity grows.
        </h3>
      </ScrollReveal>

      <StaggerContainer
        className="grid md:grid-cols-2 lg:grid-cols-3 gap-8 lg:gap-4"
        stagger={0.12}
        delay={0.1}
      >
        {plans.map(
          ({ title, popular, price, description, buttonText, benefitList }) => (
            <StaggerItem key={title} direction="up" preset="scale" distance={30}>
              <Card
                className={`card-hover ${
                  popular === PopularPlan.YES
                    ? "drop-shadow-xl shadow-black/10 dark:shadow-white/10 border-[1.5px] border-primary lg:scale-[1.1] glow-border"
                    : ""
                }`}
              >
                <CardHeader>
                  <CardTitle className="pb-2">{title}</CardTitle>
                  <CardDescription className="pb-4">
                    {description}
                  </CardDescription>
                  <div>
                    <span className="text-3xl font-bold">${price}</span>
                    <span className="text-muted-foreground"> /month</span>
                  </div>
                </CardHeader>

                <CardContent className="flex">
                  <div className="space-y-4">
                    {benefitList.map((benefit) => (
                      <span key={benefit} className="flex">
                        <Check className="text-primary mr-2" />
                        <h3>{benefit}</h3>
                      </span>
                    ))}
                  </div>
                </CardContent>

                <CardFooter>
                  <Button
                    variant={popular === PopularPlan.YES ? "default" : "secondary"}
                    className={`w-full ${popular === PopularPlan.YES ? "shimmer" : ""}`}
                  >
                    {buttonText}
                  </Button>
                </CardFooter>
              </Card>
            </StaggerItem>
          )
        )}
      </StaggerContainer>
    </section>
  );
};
