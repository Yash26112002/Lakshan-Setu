import * as React from "react";
import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const buttonVariants = cva(
  "inline-flex items-center justify-center gap-2 whitespace-nowrap font-semibold transition-colors focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-marigold/60 disabled:pointer-events-none disabled:opacity-45",
  {
    variants: {
      variant: {
        default: "bg-stamp text-white hover:bg-stamp-deep",
        outline: "border border-line bg-paper text-ink hover:border-stamp/40 hover:bg-stamp-soft/50",
        ghost: "text-ink hover:bg-stamp-soft/60",
        done: "bg-done text-white hover:bg-done/90",
        destructive: "bg-alert text-white hover:bg-alert/90",
        light: "bg-white text-stamp hover:bg-stamp-soft",
      },
      size: {
        sm: "h-9 rounded-lg px-3 text-[15px]",
        default: "h-11 rounded-xl px-5 text-base",
        lg: "h-14 rounded-2xl px-7 text-lg",
        xl: "h-[72px] rounded-2xl px-8 text-[22px]",
        icon: "h-11 w-11 rounded-xl",
      },
    },
    defaultVariants: {
      variant: "default",
      size: "default",
    },
  }
);

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {
  asChild?: boolean;
}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, asChild = false, ...props }, ref) => {
    const Comp = asChild ? Slot : "button";
    return <Comp className={cn(buttonVariants({ variant, size, className }))} ref={ref} {...props} />;
  }
);
Button.displayName = "Button";

export { buttonVariants };
