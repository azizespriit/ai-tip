"use client";

import GithubIcon from "@/components/icons/github-icon";
import LinkedInIcon from "@/components/icons/linkedin-icon";
import XIcon from "@/components/icons/x-icon";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  CardFooter,
} from "@/components/ui/card";
import Image from "next/image";
import Link from "next/link";
import { ScrollReveal, StaggerContainer, StaggerItem } from "../animations";

interface TeamProps {
  imageUrl: string;
  firstName: string;
  lastName: string;
  positions: string[];
  socialNetworks: SocialNetworkProps[];
}
interface SocialNetworkProps {
  name: string;
  url: string;
}

const teamList: TeamProps[] = [
  {
    imageUrl: "https://i.pravatar.cc/250?img=58",
    firstName: "SOC",
    lastName: "Analysts",
    positions: ["Threat triage and investigation", "Context-driven escalation"],
    socialNetworks: [
      { name: "LinkedIn", url: "https://www.linkedin.com" },
      { name: "Github", url: "https://github.com" },
      { name: "X", url: "https://x.com" },
    ],
  },
  {
    imageUrl:
      "https://images.unsplash.com/photo-1534528741775-53994a69daeb?q=80&w=1528&auto=format&fit=crop&ixlib=rb-4.0.3",
    firstName: "Threat",
    lastName: "Intel",
    positions: ["Source validation and enrichment", "IOC and CVE quality assurance"],
    socialNetworks: [
      { name: "LinkedIn", url: "https://www.linkedin.com" },
      { name: "X", url: "https://x.com" },
    ],
  },
  {
    imageUrl:
      "https://images.unsplash.com/photo-1527980965255-d3b416303d12?q=80&w=1760&auto=format&fit=crop&ixlib=rb-4.0.3",
    firstName: "Security",
    lastName: "Engineers",
    positions: ["Pipeline reliability and automation", "Integrations and response workflows"],
    socialNetworks: [
      { name: "LinkedIn", url: "https://www.linkedin.com" },
      { name: "Github", url: "https://github.com" },
    ],
  },
  {
    imageUrl:
      "https://images.unsplash.com/photo-1573497161161-c3e73707e25c?q=80&w=1587&auto=format&fit=crop&ixlib=rb-4.0.3",
    firstName: "Blue",
    lastName: "Team",
    positions: ["Detection engineering", "Operational incident response"],
    socialNetworks: [
      { name: "LinkedIn", url: "https://www.linkedin.com" },
      { name: "Github", url: "https://github.com" },
      { name: "X", url: "https://x.com" },
    ],
  },
  {
    imageUrl:
      "https://images.unsplash.com/photo-1616805765352-beedbad46b2a?q=80&w=1887&auto=format&fit=crop&ixlib=rb-4.0.3",
    firstName: "Security",
    lastName: "Architects",
    positions: ["Architecture modeling and zoning", "Asset criticality and exposure mapping"],
    socialNetworks: [{ name: "LinkedIn", url: "https://www.linkedin.com" }],
  },
  {
    imageUrl:
      "https://images.unsplash.com/photo-1573497019940-1c28c88b4f3e?q=80&w=1587&auto=format&fit=crop&ixlib=rb-4.0.3",
    firstName: "Incident",
    lastName: "Responders",
    positions: ["Containment playbooks", "Remediation coordination"],
    socialNetworks: [
      { name: "LinkedIn", url: "https://www.linkedin.com" },
      { name: "Github", url: "https://github.com" },
    ],
  },
  {
    imageUrl:
      "https://images.unsplash.com/photo-1633332755192-727a05c4013d?q=80&w=1480&auto=format&fit=crop&ixlib=rb-4.0.3",
    firstName: "Platform",
    lastName: "Admins",
    positions: ["User and role governance", "Source and integration configuration"],
    socialNetworks: [
      { name: "LinkedIn", url: "https://www.linkedin.com" },
      { name: "Github", url: "https://github.com" },
      { name: "X", url: "https://x.com" },
    ],
  },
  {
    imageUrl:
      "https://images.unsplash.com/photo-1573497019236-17f8177b81e8?q=80&w=1740&auto=format&fit=crop&ixlib=rb-4.0.3",
    firstName: "Risk",
    lastName: "Leaders",
    positions: ["Executive reporting and KPIs", "Governance and compliance alignment"],
    socialNetworks: [{ name: "X", url: "https://x.com" }],
  },
];

const socialIcon = (socialName: string) => {
  switch (socialName) {
    case "LinkedIn":
      return <LinkedInIcon />;
    case "Github":
      return <GithubIcon />;
    case "X":
      return <XIcon />;
  }
};

export const TeamSection = () => {
  return (
    <section id="team" className="container lg:w-[75%] py-24 sm:py-32">
      <div className="text-center mb-8">
        <ScrollReveal preset="blur" direction="up" distance={20}>
          <h2 className="text-lg text-primary text-center mb-2 tracking-wider">
            Team
          </h2>
        </ScrollReveal>

        <ScrollReveal preset="blur" direction="up" delay={0.08} distance={25}>
          <h2 className="text-3xl md:text-4xl text-center font-bold">
            Built for Every SOC Role
          </h2>
        </ScrollReveal>
      </div>

      <StaggerContainer
        className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-8"
        stagger={0.07}
        delay={0.1}
      >
        {teamList.map(
          ({ imageUrl, firstName, lastName, positions, socialNetworks }, index) => (
            <StaggerItem key={index} direction="up" preset="scale" distance={30}>
              <Card
                className="bg-muted/60 dark:bg-card flex flex-col h-full overflow-hidden group/hoverimg card-hover"
              >
                <CardHeader className="p-0 gap-0">
                  <div className="h-full overflow-hidden">
                    <Image
                      src={imageUrl}
                      alt=""
                      width={300}
                      height={300}
                      className="w-full aspect-square object-cover saturate-0 transition-all duration-200 ease-linear size-full group-hover/hoverimg:saturate-100 group-hover/hoverimg:scale-[1.01]"
                    />
                  </div>
                  <CardTitle className="py-6 pb-4 px-6">
                    {firstName}
                    <span className="text-primary ml-2">{lastName}</span>
                  </CardTitle>
                </CardHeader>

                {positions.map((position, i) => (
                  <CardContent
                    key={i}
                    className={`pb-0 text-muted-foreground ${
                      i === positions.length - 1 && "pb-6"
                    }`}
                  >
                    {position}
                    {i < positions.length - 1 && <span>,</span>}
                  </CardContent>
                ))}

                <CardFooter className="space-x-4 mt-auto">
                  {socialNetworks.map(({ name, url }, i) => (
                    <Link
                      key={i}
                      href={url}
                      target="_blank"
                      className="hover:opacity-80 transition-all"
                    >
                      {socialIcon(name)}
                    </Link>
                  ))}
                </CardFooter>
              </Card>
            </StaggerItem>
          )
        )}
      </StaggerContainer>
    </section>
  );
};
