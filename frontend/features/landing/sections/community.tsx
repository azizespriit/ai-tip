"use client";

import DiscordIcon from "@/components/icons/discord-icon";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { ScrollReveal, TypewriterText } from "../animations";

export const CommunitySection = () => {
  return (
    <section id="community" className="py-12">
      <hr className="border-secondary" />
      <div className="container py-20">
        <ScrollReveal preset="scale" direction="none" distance={0} duration={0.7}>
          <Card className="mx-auto w-full max-w-6xl border-secondary/70 bg-card/70 text-center backdrop-blur-sm cyber-scan">
            <CardHeader className="items-center space-y-5 pt-10 px-4 md:px-10">
              <ScrollReveal preset="scale" direction="none" delay={0.2} distance={0}>
                <div className="mb-2 flex justify-center">
                  <DiscordIcon />
                </div>
              </ScrollReveal>
              <CardTitle className="w-full max-w-5xl mx-auto text-center font-bold leading-tight tracking-tight">
                <span className="block text-4xl md:text-6xl">
                  Ready to strengthen your
                </span>
                <TypewriterText
                  text="SOC community?"
                  className="mt-2 block text-5xl md:text-7xl text-transparent bg-linear-to-r from-[#D247BF] to-primary bg-clip-text"
                  speed={65}
                  startDelay={180}
                />
              </CardTitle>
            </CardHeader>

            <CardContent className="mx-auto w-full max-w-4xl px-6 md:px-10 text-center text-lg md:text-2xl leading-relaxed text-muted-foreground">
              Join our cybersecurity community to share playbooks, discuss CTI
              trends, and improve architecture-aware defense strategies together.
            </CardContent>

            <CardFooter className="justify-center pb-10">
              <Button asChild size="lg" className="shimmer">
                <a href="https://discord.com/" target="_blank" rel="noreferrer">
                  Join Discord
                </a>
              </Button>
            </CardFooter>
          </Card>
        </ScrollReveal>
      </div>
      <hr className="border-secondary" />
    </section>
  );
};
