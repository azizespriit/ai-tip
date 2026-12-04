"use client";

import { Separator } from "@/components/ui/separator";
import { ChevronsDownIcon } from "lucide-react";
import Link from "next/link";
import { ScrollReveal } from "../animations";

interface FooterLink {
  label: string;
  href: string;
  external?: boolean;
}

interface FooterColumn {
  title: string;
  links: FooterLink[];
}

const footerColumns: FooterColumn[] = [
  {
    title: "Resources",
    links: [
      { label: "Architecture Upload", href: "#features" },
      { label: "CTI Pipeline", href: "#services" },
      { label: "IOC Explorer", href: "#features" },
    ],
  },
  {
    title: "Platform",
    links: [
      { label: "Dashboard", href: "/login" },
      { label: "Analyst Workspace", href: "/login" },
      { label: "Admin Console", href: "/login" },
    ],
  },
  {
    title: "Help",
    links: [
      { label: "Contact Us", href: "#contact" },
      { label: "FAQ", href: "#faq" },
      { label: "Request Demo", href: "/register" },
    ],
  },
  {
    title: "Community",
    links: [
      { label: "Discord", href: "https://discord.com/", external: true },
      { label: "GitHub", href: "https://github.com", external: true },
      { label: "LinkedIn", href: "https://linkedin.com", external: true },
    ],
  },
];

export const FooterSection = () => {
  return (
    <footer id="footer" className="container pb-20 pt-14 sm:pb-24 sm:pt-16">
      <ScrollReveal preset="fade" direction="up" distance={30} duration={0.7}>
        <div className="mx-auto w-full max-w-[1800px] rounded-3xl border border-secondary/70 bg-card/70 px-6 py-10 shadow-sm sm:px-10 sm:py-12 lg:px-14 lg:py-14">
          <div className="grid grid-cols-1 gap-y-10 md:grid-cols-2 lg:grid-cols-5 lg:gap-x-14">
            <div className="lg:col-span-2">
              <Link href="/" className="flex font-bold items-center">
                <ChevronsDownIcon className="w-9 h-9 mr-2 bg-linear-to-tr from-primary via-primary/70 to-primary rounded-lg border border-secondary" />
                <h3 className="text-2xl">MedShields</h3>
              </Link>
              <p className="mt-5 max-w-lg text-[1.05rem] leading-relaxed text-muted-foreground">
                Context-aware threat intelligence for SOC teams. Correlate
                architecture, CTI evidence, and response workflows in one platform.
              </p>
            </div>

            {footerColumns.map((column) => (
              <div key={column.title} className="flex flex-col gap-3">
                <h3 className="text-lg font-bold">{column.title}</h3>
                {column.links.map((link) => (
                  <Link
                    key={`${column.title}-${link.label}`}
                    href={link.href}
                    target={link.external ? "_blank" : undefined}
                    rel={link.external ? "noreferrer" : undefined}
                    className="text-base leading-7 text-muted-foreground opacity-90 transition-opacity hover:opacity-100"
                  >
                    {link.label}
                  </Link>
                ))}
              </div>
            ))}
          </div>

          <Separator className="my-8 bg-border/80" />
          <section className="flex flex-col gap-3 text-base text-muted-foreground md:flex-row md:items-center md:justify-between">
            <h3>&copy; {new Date().getFullYear()} MedShields Capstone Team</h3>
            <p className="md:pr-1">All rights reserved.</p>
          </section>
        </div>
      </ScrollReveal>
    </footer>
  );
};
