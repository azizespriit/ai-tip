"use client";

import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  Carousel,
  CarouselContent,
  CarouselItem,
  CarouselNext,
  CarouselPrevious,
} from "@/components/ui/carousel";
import { Star } from "lucide-react";
import { ScrollReveal } from "../animations";

interface ReviewProps {
  image: string;
  name: string;
  userName: string;
  comment: string;
  rating: number;
}

const reviewList: ReviewProps[] = [
  {
    image: "https://i.pravatar.cc/150?img=11",
    name: "Nadia Bennani",
    userName: "SOC Analyst",
    comment:
      "The architecture-aware triage helps us separate noise from incidents that actually affect our stack.",
    rating: 5.0,
  },
  {
    image: "https://i.pravatar.cc/150?img=24",
    name: "Thomas Reed",
    userName: "Threat Intelligence Engineer",
    comment:
      "The CTI pipeline gives us cleaner intelligence and richer IOC context than manual feed reviews.",
    rating: 4.9,
  },
  {
    image: "https://i.pravatar.cc/150?img=32",
    name: "Sara Martins",
    userName: "Security Architect",
    comment:
      "The architecture profile plus RAG chat makes security reviews faster for technical and non-technical stakeholders.",
    rating: 4.9,
  },
  {
    image: "https://i.pravatar.cc/150?img=46",
    name: "Khalid Farouk",
    userName: "Blue Team Lead",
    comment:
      "Deterministic scoring and visible evidence give our team confidence when escalating critical threats.",
    rating: 4.8,
  },
  {
    image: "https://i.pravatar.cc/150?img=53",
    name: "Elena Novak",
    userName: "Incident Responder",
    comment:
      "Having IOC extraction, CVE enrichment, and remediation guidance in one workflow saves hours every week.",
    rating: 5.0,
  },
  {
    image: "https://i.pravatar.cc/150?img=64",
    name: "Youssef Amrani",
    userName: "Security Operations Manager",
    comment:
      "MedShields is a strong operational layer for teams that need context-aware decisions, not another feed dashboard.",
    rating: 5.0,
  },
];

export const TestimonialSection = () => {
  return (
    <section id="testimonials" className="container py-24 sm:py-32">
      <div className="text-center mb-8">
        <ScrollReveal preset="blur" direction="up" distance={20}>
          <h2 className="text-lg text-primary text-center mb-2 tracking-wider">
            Testimonials
          </h2>
        </ScrollReveal>

        <ScrollReveal preset="blur" direction="up" delay={0.08} distance={25}>
          <h2 className="text-3xl md:text-4xl text-center font-bold mb-4">
            What Security Teams Are Saying
          </h2>
        </ScrollReveal>
      </div>

      <ScrollReveal preset="fade" direction="up" delay={0.2} distance={40}>
        <Carousel
          opts={{ align: "start" }}
          className="relative w-[80%] sm:w-[90%] lg:max-w-screen-xl mx-auto"
        >
          <CarouselContent>
            {reviewList.map((review) => (
              <CarouselItem
                key={review.name}
                className="md:basis-1/2 lg:basis-1/3"
              >
                <Card className="bg-muted/50 dark:bg-card h-full card-hover">
                  <CardContent className="pt-6 pb-0">
                    <div className="flex gap-1 pb-6">
                      {Array.from({ length: 5 }).map((_, i) => (
                        <Star
                          key={i}
                          className="size-4 fill-primary text-primary"
                        />
                      ))}
                    </div>
                    {`"${review.comment}"`}
                  </CardContent>
                  <CardHeader>
                    <div className="flex flex-row items-center gap-4">
                      <Avatar>
                        <AvatarImage src={review.image} alt={review.name} />
                        <AvatarFallback>{review.name.slice(0, 2)}</AvatarFallback>
                      </Avatar>
                      <div className="flex flex-col">
                        <CardTitle className="text-lg">{review.name}</CardTitle>
                        <CardDescription>{review.userName}</CardDescription>
                      </div>
                    </div>
                  </CardHeader>
                </Card>
              </CarouselItem>
            ))}
          </CarouselContent>
          <CarouselPrevious />
          <CarouselNext />
        </Carousel>
      </ScrollReveal>
    </section>
  );
};
