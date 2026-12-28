import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// base "./": Der fertige Ordner dist/ funktioniert auch in einem Unterordner der Website
export default defineConfig({ base: "./", plugins: [react()] });
