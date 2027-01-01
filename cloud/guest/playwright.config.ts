import {defineConfig} from '@playwright/test';
export default defineConfig({workers:1,timeout:300000,expect:{timeout:30000},testDir:'.',
testMatch:/.*spec.ts/, use:{channel:'chrome',viewport:{width:1366,height:768},
ignoreHTTPSErrors:!process.env.LIVE_GUEST,
baseURL:process.env.LIVE_GUEST?'https://muletrace-jagteraho-567f.vercel.app':'https://localhost:15174'}})


