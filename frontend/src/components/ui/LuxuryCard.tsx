import { motion } from "framer-motion";
import type { ReactNode } from "react";

interface LuxuryCardProps {
  children: ReactNode;
  className?: string;
}

export function LuxuryCard({ children, className = "" }: LuxuryCardProps) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.22, ease: "easeOut" }}
      className={`rounded-2xl border border-white/[0.07] bg-obsidian-900/90 p-5 shadow-luxury backdrop-blur-md ${className}`}
    >
      {children}
    </motion.div>
  );
}
