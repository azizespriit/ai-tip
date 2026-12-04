"use client";

import {
  Card,
  CardContent,
  CardFooter,
  CardHeader,
} from "@/components/ui/card";
import { Building2, Clock, Mail, Phone } from "lucide-react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from "@/components/ui/form";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { ScrollReveal, StaggerContainer, StaggerItem } from "../animations";

const formSchema = z.object({
  firstName: z.string().min(2).max(255),
  lastName: z.string().min(2).max(255),
  email: z.string().email(),
  subject: z.string().min(2).max(255),
  message: z.string(),
});

export const ContactSection = () => {
  const form = useForm<z.infer<typeof formSchema>>({
    resolver: zodResolver(formSchema),
    defaultValues: {
      firstName: "",
      lastName: "",
      email: "",
      subject: "Platform Demo",
      message: "",
    },
  });

  function onSubmit(values: z.infer<typeof formSchema>) {
    const { firstName, lastName, email, subject, message } = values;
    const mailToLink = `mailto:contact@medshields.io?subject=${subject}&body=Hello, I am ${firstName} ${lastName}. My email is ${email}. %0D%0A%0D%0A${message}`;
    window.location.assign(mailToLink);
  }

  return (
    <section id="contact" className="container py-24 sm:py-32">
      <section className="grid grid-cols-1 md:grid-cols-2 gap-8">
        <div>
          <ScrollReveal direction="left" preset="fade" distance={40}>
            <div className="mb-4">
              <h2 className="text-lg text-primary mb-2 tracking-wider">
                Contact
              </h2>
              <h2 className="text-3xl md:text-4xl font-bold">Connect With Us</h2>
            </div>
          </ScrollReveal>

          <ScrollReveal direction="left" preset="fade" delay={0.1} distance={30}>
            <p className="mb-8 text-muted-foreground lg:w-5/6">
              Tell us about your environment, objectives, and SOC workflow. We can
              help you evaluate MedShields for your team or academic project.
            </p>
          </ScrollReveal>

          <StaggerContainer className="flex flex-col gap-4" stagger={0.1} delay={0.15}>
            <StaggerItem direction="left" distance={25}>
              <div>
                <div className="flex gap-2 mb-1">
                  <Building2 />
                  <div className="font-bold">Find us</div>
                </div>
                <div>Esprit School of Engineering, Ariana, Tunisia</div>
              </div>
            </StaggerItem>

            <StaggerItem direction="left" distance={25}>
              <div>
                <div className="flex gap-2 mb-1">
                  <Phone />
                  <div className="font-bold">Call us</div>
                </div>
                <div>+216 70 000 000</div>
              </div>
            </StaggerItem>

            <StaggerItem direction="left" distance={25}>
              <div>
                <div className="flex gap-2 mb-1">
                  <Mail />
                  <div className="font-bold">Mail us</div>
                </div>
                <div>contact@medshields.io</div>
              </div>
            </StaggerItem>

            <StaggerItem direction="left" distance={25}>
              <div>
                <div className="flex gap-2">
                  <Clock />
                  <div className="font-bold">Visit hours</div>
                </div>
                <div>
                  <div>Monday - Friday</div>
                  <div>9AM - 6PM</div>
                </div>
              </div>
            </StaggerItem>
          </StaggerContainer>
        </div>

        <ScrollReveal direction="right" preset="scale" delay={0.15} distance={40}>
          <Card className="bg-muted/60 dark:bg-card card-hover">
            <CardHeader className="text-primary text-2xl"> </CardHeader>
            <CardContent>
              <Form {...form}>
                <form
                  onSubmit={form.handleSubmit(onSubmit)}
                  className="grid w-full gap-4"
                >
                  <div className="flex flex-col md:!flex-row gap-8">
                    <FormField
                      control={form.control}
                      name="firstName"
                      render={({ field }) => (
                        <FormItem className="w-full">
                          <FormLabel>First Name</FormLabel>
                          <FormControl>
                            <Input placeholder="John" {...field} />
                          </FormControl>
                          <FormMessage />
                        </FormItem>
                      )}
                    />
                    <FormField
                      control={form.control}
                      name="lastName"
                      render={({ field }) => (
                        <FormItem className="w-full">
                          <FormLabel>Last Name</FormLabel>
                          <FormControl>
                            <Input placeholder="Doe" {...field} />
                          </FormControl>
                          <FormMessage />
                        </FormItem>
                      )}
                    />
                  </div>

                  <FormField
                    control={form.control}
                    name="email"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Email</FormLabel>
                        <FormControl>
                          <Input
                            type="email"
                            placeholder="you@company.com"
                            {...field}
                          />
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <FormField
                    control={form.control}
                    name="subject"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Subject</FormLabel>
                        <Select
                          onValueChange={field.onChange}
                          defaultValue={field.value}
                        >
                          <FormControl>
                            <SelectTrigger>
                              <SelectValue placeholder="Select a subject" />
                            </SelectTrigger>
                          </FormControl>
                          <SelectContent>
                            <SelectItem value="Platform Demo">Platform Demo</SelectItem>
                            <SelectItem value="Architecture Upload">
                              Architecture Upload
                            </SelectItem>
                            <SelectItem value="CTI Pipeline Setup">
                              CTI Pipeline Setup
                            </SelectItem>
                            <SelectItem value="Threat Scoring">Threat Scoring</SelectItem>
                            <SelectItem value="Ticket Automation">
                              Ticket Automation
                            </SelectItem>
                          </SelectContent>
                        </Select>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <FormField
                    control={form.control}
                    name="message"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Message</FormLabel>
                        <FormControl>
                          <Textarea
                            rows={5}
                            placeholder="Tell us about your SOC context and what you want to improve."
                            className="resize-none"
                            {...field}
                          />
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <Button className="mt-4">Send message</Button>
                </form>
              </Form>
            </CardContent>
            <CardFooter />
          </Card>
        </ScrollReveal>
      </section>
    </section>
  );
};
