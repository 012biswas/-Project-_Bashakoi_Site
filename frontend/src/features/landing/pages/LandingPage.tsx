import { Beliefs } from "@/features/landing/components/Beliefs";
import { Hero } from "@/features/landing/components/Hero";
import { PhotoSlideshow } from "@/features/landing/components/PhotoSlideshow";
import { Team } from "@/features/landing/components/Team";
import { GeometricBackground } from "@/shared/components/GeometricBackground";

export function LandingPage() {
  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-10 px-4 pb-10">
      <GeometricBackground />
      <Hero />
      <PhotoSlideshow />
      <Beliefs />
      <Team />
    </div>
  );
}
