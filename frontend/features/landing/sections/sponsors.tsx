"use client";

import { Icon } from "@/components/ui/icon";
import { Card, CardContent } from "@/components/ui/card";
import {
  Carousel,
  CarouselContent,
  CarouselItem,
  CarouselNext,
  CarouselPrevious,
} from "@/components/ui/carousel";
import {
  Database,
  Rss,
  ShieldCheck,
  Ticket,
  TriangleAlert,
  type LucideIcon,
} from "lucide-react";
import { ScrollReveal } from "../animations";

interface IntegrationProps {
  icon: LucideIcon;
  name: string;
}

const integrations: IntegrationProps[] = [
  { icon: ShieldCheck, name: "CISA KEV" },
  { icon: TriangleAlert, name: "FIRST EPSS" },
  { icon: Database, name: "NVD API" },
  { icon: Rss, name: "Security RSS" },
  { icon: Ticket, name: "Trello" },
];

export const SponsorsSection = () => {
  return (
    <section id="sponsors" className="container pb-24 sm:pb-32">
      <ScrollReveal preset="blur" direction="up" distance={20}>
        <h2 className="text-lg md:text-xl text-center mb-8">
          Integrated Threat Sources and Response Channels
        </h2>
      </ScrollReveal>

      <ScrollReveal preset="fade" direction="up" delay={0.15} distance={30}>
        <Carousel
          opts={{ align: "start", loop: true }}
          className="relative w-[90%] md:w-[84%] mx-auto"
        >
          <CarouselContent>
            {integrations.map(({ icon, name }) => (
              <CarouselItem
                key={name}
                className="basis-1/2 md:basis-1/3 lg:basis-1/5"
              >
                <Card className="h-24 border-secondary bg-muted/60 dark:bg-card card-hover">
                  <CardContent className="flex h-full items-center justify-center gap-2 px-4">
                    <Icon icon={icon} size={20} className="text-primary" />
                    <span className="text-base md:text-lg font-semibold">{name}</span>
                  </CardContent>
                </Card>
              </CarouselItem>
            ))}
          </CarouselContent>
          <CarouselPrevious className="-left-3 md:-left-6 border-secondary bg-background/90" />
          <CarouselNext className="-right-3 md:-right-6 border-secondary bg-background/90" />
        </Carousel>
      </ScrollReveal>
    </section>
  );
};
