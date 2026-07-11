import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  build: {
    rollupOptions: {
      output: {
        manualChunks(id) {
          const moduleId = id.replaceAll("\\", "/");
          if (!moduleId.includes("/node_modules/")) return undefined;
          if (/\/node_modules\/(react|react-dom|scheduler)\//.test(moduleId)) return "react-runtime";
          if (moduleId.includes("/node_modules/@ant-design/icons/")) return "antd-icons";
          if (moduleId.includes("/node_modules/rc-") || moduleId.includes("/node_modules/@rc-component/")) {
            return "antd-runtime";
          }
          if (moduleId.includes("/node_modules/@ant-design/")) return "antd-runtime";
          if (moduleId.includes("/node_modules/antd/")) return "antd-components";
          return "vendor";
        },
      },
    },
  },
});
