"use client";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { ArrowRight } from "lucide-react";
import { useTheme } from "next-themes";
import Image from "next/image";
import Link from "next/link";
import { motion } from "motion/react";
import { GlowOrb } from "../animations";

const ease = [0.22, 1, 0.36, 1] as const;

export const HeroSection = () => {
  const { theme } = useTheme();

  return (
    <section className="container w-full relative overflow-hidden">
      {/* Background glow orbs */}
      <GlowOrb
        color="hsl(199 89% 48%)"
        size={500}
        className="-top-40 -left-40"
        delay={0}
      />
      <GlowOrb
        color="hsl(280 70% 55%)"
        size={400}
        className="-top-20 -right-40"
        delay={2}
      />

      <div className="grid place-items-center lg:max-w-7xl gap-8 mx-auto py-20 md:py-32">
        <div className="text-center space-y-8">
          {/* Badge — pops in with scale */}
          <motion.div
            initial={{ opacity: 0, scale: 0.8, y: -10 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.1, ease }}
          >
            <Badge variant="outline" className="text-sm py-2 gradient-ring">
              <span className="mr-2 text-primary">
                <Badge>MVP</Badge>
              </span>
              <span>Architecture-aware CTI for SOC analysts</span>
            </Badge>
          </motion.div>

          {/* Headline — word-by-word stagger */}
          <motion.div
            className="max-w-4xl mx-auto text-center text-4xl md:text-6xl font-bold"
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.7, delay: 0.3, ease }}
          >
            <h1>
              {"Prioritize threats with ".split(" ").map((word, i) => (
                <motion.span
                  key={i}
                  initial={{ opacity: 0, y: 20, filter: "blur(4px)" }}
                  animate={{ opacity: 1, y: 0, filter: "blur(0px)" }}
                  transition={{
                    duration: 0.5,
                    delay: 0.4 + i * 0.08,
                    ease,
                  }}
                  style={{ display: "inline-block", marginRight: "0.3em" }}
                >
                  {word}
                </motion.span>
              ))}
              <motion.span
                className="text-transparent px-2 bg-linear-to-r from-[#D247BF] to-primary bg-clip-text"
                initial={{ opacity: 0, scale: 0.9, filter: "blur(6px)" }}
                animate={{ opacity: 1, scale: 1, filter: "blur(0px)" }}
                transition={{ duration: 0.7, delay: 0.8, ease }}
              >
                MedShields
              </motion.span>
              <motion.span
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ duration: 0.4, delay: 1.0, ease }}
                style={{ display: "inline-block", marginLeft: "0.2em" }}
              >
                context
              </motion.span>
            </h1>
          </motion.div>

          {/* Subheading */}
          <motion.p
            className="max-w-screen-md mx-auto text-xl text-muted-foreground"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0.9, ease }}
          >
            MedShields correlates real-time threat intelligence with your uploaded IT
            architecture so your team can focus on high-impact risks, not alert
            noise.
          </motion.p>

          {/* CTA buttons */}
          <motion.div
            className="space-y-4 md:space-y-0 md:space-x-4"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 1.1, ease }}
          >
            <Button asChild className="w-5/6 md:w-1/4 font-bold group/arrow shimmer">
              <Link href="/login">
                Start Analysis
                <ArrowRight className="size-5 ml-2 group-hover/arrow:translate-x-1 transition-transform" />
              </Link>
            </Button>

            <Button
              asChild
              variant="secondary"
              className="w-5/6 md:w-1/4 font-bold"
            >
              <Link href="/register">Request Demo Access</Link>
            </Button>
          </motion.div>
        </div>

        {/* Hero image — scale-in with blur */}
        <motion.div
          className="relative group mt-14"
          initial={{ opacity: 0, y: 60, scale: 0.95 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          transition={{ duration: 0.9, delay: 1.3, ease }}
        >
          <div className="absolute top-2 lg:-top-8 left-1/2 transform -translate-x-1/2 w-[90%] mx-auto h-24 lg:h-80 bg-primary/50 rounded-full blur-3xl" />
          <Image
            width={1200}
            height={1200}
            className="w-full md:w-300 mx-auto rounded-lg relative leading-none flex items-center border border-t-2 border-secondary border-t-primary/30"
            src={
              theme === "light"
                ? "/hero-image-light.jpeg"
                : "/hero-image-dark.jpeg"
            }
            alt="MedShields dashboard"
          />
          <div className="absolute bottom-0 left-0 w-full h-20 md:h-28 bg-linear-to-b from-background/0 via-background/50 to-background rounded-lg" />
        </motion.div>
      </div>
    </section>
  );
};
