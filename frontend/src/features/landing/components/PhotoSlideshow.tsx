import { useTranslation } from "react-i18next";

const PHOTOS = [
  { src: "/images/dhaka-1.jpg", alt: "landing.photo.flyover" },
  { src: "/images/dhaka-6.jpg", alt: "landing.photo.bridge" },
  { src: "/images/dhaka-2.jpg", alt: "landing.photo.expressway" },
  { src: "/images/dhaka-4.jpg", alt: "landing.photo.dense" },
  { src: "/images/dhaka-3.jpg", alt: "landing.photo.green" },
  { src: "/images/dhaka-5.jpg", alt: "landing.photo.sunrise" },
  { src: "/images/dhaka-7.jpg", alt: "landing.photo.sunset" },
];

/** Drifts left to right. The list is rendered twice so the loop has no seam. */
export function PhotoSlideshow() {
  const { t } = useTranslation();
  return (
    <section aria-label={t("landing.photos")} className="overflow-hidden rounded-panel motion-reduce:overflow-x-auto">
      <div className="slideshow flex w-max">
        {[...PHOTOS, ...PHOTOS].map((photo, index) => (
          <img
            key={index}
            src={photo.src}
            alt={index < PHOTOS.length ? t(photo.alt) : ""}
            aria-hidden={index >= PHOTOS.length}
            className="mr-3 h-56 w-80 shrink-0 rounded-panel object-cover md:h-72 md:w-[28rem]"
          />
        ))}
      </div>
    </section>
  );
}
