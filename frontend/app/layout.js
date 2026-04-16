import { Space_Grotesk, IBM_Plex_Mono } from "next/font/google";
import "./globals.css";

const displayFont = Space_Grotesk({
  subsets: ["latin"],
  variable: "--font-display",
  weight: ["400", "500", "700"]
});

const codeFont = IBM_Plex_Mono({
  subsets: ["latin"],
  variable: "--font-code",
  weight: ["400", "500"]
});

export const metadata = {
  title: "CAD Script Studio",
  description: "Natural language to Blender and CadQuery script generator"
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body className={`${displayFont.variable} ${codeFont.variable}`}>{children}</body>
    </html>
  );
}
