"use client";

import { useState } from "react";

type PptAssetImageProps = {
  src: string;
  alt: string;
  className?: string;
  width?: number;
  height?: number;
};

/** public/presentation-assets/ 이미지 — 없으면 렌더하지 않음 */
export default function PptAssetImage({
  src,
  alt,
  className = "",
  width,
  height,
}: PptAssetImageProps) {
  const [visible, setVisible] = useState(true);

  if (!visible) {
    return null;
  }

  return (
    // eslint-disable-next-line @next/next/no-img-element
    <img
      src={src}
      alt={alt}
      width={width}
      height={height}
      className={className}
      onError={() => setVisible(false)}
    />
  );
}
