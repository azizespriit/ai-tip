"use client";

import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";
import { ScrollReveal, StaggerContainer, StaggerItem } from "../animations";

interface FAQProps {
  question: string;
  answer: string;
  value: string;
}

const FAQList: FAQProps[] = [
  {
    question: "What makes MedShields different from a normal threat feed reader?",
    answer:
      "MedShields adds architecture context to threat intelligence. Instead of showing raw feed volume, it maps threats to your own zones, assets, and services so analysts can prioritize what truly affects the environment.",
    value: "item-1",
  },
  {
    question: "Which data sources does the platform use in the MVP?",
    answer:
      "The MVP pipeline ingests and enriches data from RSS security feeds, CISA KEV, FIRST EPSS, and NVD. It then extracts IOCs, classifies content, and stores semantic embeddings for retrieval workflows.",
    value: "item-2",
  },
  {
    question: "Can MedShields run without sending data to external AI APIs?",
    answer:
      "Yes. The platform is designed for local-first AI execution. LLM generation, embeddings, reranking, and classification can run locally through Ollama and in-process model services.",
    value: "item-3",
  },
  {
    question: "Who can access which parts of the platform?",
    answer:
      "Access is role-based. Admins manage users and settings, analysts run investigations and workflows, and viewers have read-only visibility for dashboards and threat summaries.",
    value: "item-4",
  },
  {
    question: "How does MedShields help incident response teams?",
    answer:
      "The platform links scoring, IOC evidence, remediation guidance, and ticketing workflows so teams can move from detection to action quickly with traceable context.",
    value: "item-5",
  },
];

export const FAQSection = () => {
  return (
    <section id="faq" className="container md:w-[920px] py-24 sm:py-32">
      <div className="text-center mb-8">
        <ScrollReveal preset="blur" direction="up" distance={20}>
          <h2 className="text-lg text-primary text-center mb-2 tracking-wider">
            FAQs
          </h2>
        </ScrollReveal>

        <ScrollReveal preset="blur" direction="up" delay={0.08} distance={25}>
          <h2 className="text-3xl md:text-4xl text-center font-bold">
            Common Questions
          </h2>
        </ScrollReveal>
      </div>

      <StaggerContainer stagger={0.1} delay={0.1}>
        <Accordion type="single" collapsible className="space-y-4">
          {FAQList.map(({ question, answer, value }) => (
            <StaggerItem key={value} direction="up" preset="fade" distance={20}>
              <AccordionItem
                value={value}
                className="rounded-xl border border-secondary bg-muted/70 px-6"
              >
                <AccordionTrigger className="text-left text-base md:text-lg py-6 hover:no-underline">
                  {question}
                </AccordionTrigger>
                <AccordionContent className="pb-6 text-base text-muted-foreground leading-7">
                  {answer}
                </AccordionContent>
              </AccordionItem>
            </StaggerItem>
          ))}
        </Accordion>
      </StaggerContainer>
    </section>
  );
};
