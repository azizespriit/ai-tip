"use client";

import { ChevronsDown, LogIn, Menu, Moon, Sun } from "lucide-react";
import React from "react";
import {
  Sheet,
  SheetContent,
  SheetFooter,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
} from "@/components/ui/sheet";
import { Separator } from "@/components/ui/separator";
import {
  NavigationMenu,
  NavigationMenuContent,
  NavigationMenuItem,
  NavigationMenuList,
  NavigationMenuTrigger,
} from "@/components/ui/navigation-menu";
import { Button } from "@/components/ui/button";
import Link from "next/link";
import Image from "next/image";
import { useTheme } from "next-themes";
import { motion } from "motion/react";

const ease = [0.22, 1, 0.36, 1] as const;

const ToggleTheme = ({ className = "" }: { className?: string }) => {
  const { theme, setTheme } = useTheme();

  return (
    <Button
      onClick={() => setTheme(theme === "light" ? "dark" : "light")}
      size="sm"
      variant="ghost"
      className={className}
    >
      <div className="flex gap-2 dark:hidden">
        <Moon className="size-5" />
        <span className="block lg:hidden">Dark</span>
      </div>
      <div className="hidden dark:flex gap-2">
        <Sun className="size-5" />
        <span className="block lg:hidden">Light</span>
      </div>
      <span className="sr-only">Toggle theme</span>
    </Button>
  );
};

interface RouteProps {
  href: string;
  label: string;
}

interface FeatureProps {
  title: string;
  description: string;
}

const routeList: RouteProps[] = [
  { href: "#features", label: "Features" },
  { href: "#testimonials", label: "Testimonials" },
  { href: "#contact", label: "Contact" },
  { href: "#faq", label: "FAQ" },
];

const featureList: FeatureProps[] = [
  {
    title: "Architecture-Aware CTI",
    description:
      "Correlate external threats against your own zones, assets, and services.",
  },
  {
    title: "Deterministic Scoring",
    description:
      "Use explainable relevance and risk models to prioritize what matters first.",
  },
  {
    title: "Local-First AI",
    description:
      "Run LLM, embeddings, and classification locally for stronger data control.",
  },
];

export const LandingNavbar = () => {
  const [isOpen, setIsOpen] = React.useState(false);

  return (
    <motion.header
      className="shadow-inner bg-opacity-15 w-[90%] md:w-[70%] lg:w-[75%] lg:max-w-7xl top-5 mx-auto sticky border border-secondary z-40 rounded-2xl flex justify-between items-center p-2 bg-card backdrop-blur-sm"
      initial={{ opacity: 0, y: -30 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.6, delay: 0.05, ease }}
    >
      <Link href="/" className="font-bold text-lg flex items-center">
        <ChevronsDown className="bg-linear-to-tr border-secondary from-primary via-primary/70 to-primary rounded-lg w-9 h-9 mr-2 border text-white" />
        MedShields
      </Link>

      <div className="flex items-center lg:hidden">
        <Sheet open={isOpen} onOpenChange={setIsOpen}>
          <SheetTrigger asChild>
            <Menu
              onClick={() => setIsOpen(!isOpen)}
              className="cursor-pointer"
            />
          </SheetTrigger>
          <SheetContent
            side="left"
            className="flex flex-col justify-between rounded-tr-2xl rounded-br-2xl bg-card border-secondary"
          >
            <div>
              <SheetHeader className="mb-4 ml-4">
                <SheetTitle className="flex items-center">
                  <Link href="/" className="flex items-center">
                    <ChevronsDown className="bg-linear-to-tr border-secondary from-primary via-primary/70 to-primary rounded-lg w-9 h-9 mr-2 border text-white" />
                    MedShields
                  </Link>
                </SheetTitle>
              </SheetHeader>
              <div className="flex flex-col gap-2">
                {routeList.map(({ href, label }) => (
                  <Button
                    key={href}
                    onClick={() => setIsOpen(false)}
                    asChild
                    variant="ghost"
                    className="justify-start text-base"
                  >
                    <Link href={href}>{label}</Link>
                  </Button>
                ))}
                <Button
                  onClick={() => setIsOpen(false)}
                  asChild
                  className="mt-2 justify-start gap-2"
                >
                  <Link href="/login">
                    <LogIn className="size-4" />
                    Login
                  </Link>
                </Button>
              </div>
            </div>
            <SheetFooter className="flex-col sm:flex-col justify-start items-start">
              <Separator className="mb-2" />
              <ToggleTheme className="w-full justify-start" />
            </SheetFooter>
          </SheetContent>
        </Sheet>
      </div>

      <div className="hidden lg:flex items-center mx-auto">
        <NavigationMenu viewport={false}>
          <NavigationMenuList>
            <NavigationMenuItem>
              <NavigationMenuTrigger className="bg-card text-base">
                Platform
              </NavigationMenuTrigger>
              <NavigationMenuContent>
                <div className="grid w-150 grid-cols-2 gap-5 p-4">
                  <Image
                    src="/hero-image-dark.jpeg"
                    alt="MedShields platform preview"
                    className="h-full w-full rounded-md object-cover"
                    width={600}
                    height={600}
                  />
                  <ul className="flex flex-col gap-2">
                    {featureList.map(({ title, description }) => (
                      <li
                        key={title}
                        className="rounded-md p-3 text-sm hover:bg-muted"
                      >
                        <p className="mb-1 font-semibold leading-none text-foreground">
                          {title}
                        </p>
                        <p className="line-clamp-2 text-muted-foreground">
                          {description}
                        </p>
                      </li>
                    ))}
                  </ul>
                </div>
              </NavigationMenuContent>
            </NavigationMenuItem>
          </NavigationMenuList>
        </NavigationMenu>

        {routeList.map(({ href, label }, i) => (
          <motion.div
            key={href}
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.4, delay: 0.2 + i * 0.08, ease }}
          >
            <Link
              href={href}
              className="text-base px-2 hover:text-foreground/80 transition-colors"
            >
              {label}
            </Link>
          </motion.div>
        ))}
      </div>

      <motion.div
        className="hidden lg:flex items-center"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ duration: 0.5, delay: 0.5, ease }}
      >
        <ToggleTheme className="justify-center px-2" />
        <Button
          asChild
          size="sm"
          className="ml-2 rounded-xl px-4 h-9 gap-2 font-semibold bg-primary text-primary-foreground shadow-[0_8px_22px_-12px_hsl(var(--primary)/0.9)] hover:scale-[1.02] hover:brightness-110 transition-all duration-200"
        >
          <Link href="/login">
            <LogIn className="size-4" />
            Login
          </Link>
        </Button>
      </motion.div>
    </motion.header>
  );
};
