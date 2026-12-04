import type { LucideIcon, LucideProps } from "lucide-react";
import { cn } from "@/lib/utils";

type IconProps = LucideProps & {
  icon: LucideIcon;
};

function Icon({ icon: IconComponent, className, ...props }: IconProps) {
  return (
    <IconComponent
      data-slot="icon"
      className={cn(className)}
      {...props}
    />
  );
}

export { Icon };
