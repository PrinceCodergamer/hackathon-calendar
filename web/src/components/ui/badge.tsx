import * as React from 'react';
import { cva, type VariantProps } from 'class-variance-authority';
import { cn } from '@/lib/utils';

const badgeVariants = cva(
  'inline-flex items-center gap-1 rounded-full border text-xs font-medium px-2.5 py-0.5 transition-colors focus:outline-none',
  {
    variants: {
      variant: {
        default: 'border-transparent bg-secondary text-ink',
        outline: 'border-border text-ink-1',
        brand: 'border-transparent bg-brand text-brand-foreground',
        reg: 'border-transparent bg-reg-soft text-reg',
        sub: 'border-transparent bg-sub-soft text-sub',
        launch: 'border-transparent bg-launch-soft text-launch',
        destructive: 'border-transparent bg-destructive/10 text-destructive',
      },
    },
    defaultVariants: { variant: 'default' },
  },
);

export interface BadgeProps
  extends React.HTMLAttributes<HTMLDivElement>,
    VariantProps<typeof badgeVariants> {}

function Badge({ className, variant, ...props }: BadgeProps) {
  return <div className={cn(badgeVariants({ variant }), className)} {...props} />;
}

export { Badge, badgeVariants };