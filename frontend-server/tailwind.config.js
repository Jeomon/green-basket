/** Green Basket theme.
 *
 * The original views were written against Tailwind's default `slate` and `green`. Rather than edit
 * every class in 60 files, those two scales are redefined here: `slate` is now a soft, slightly
 * green-tinted neutral and `green` is the brand colour. Views that still say bg-slate-200 or
 * bg-green-600 therefore pick up the new look; the main pages are restyled on top of that.
 */
module.exports = {
  content: ['./public/index.html', './src/**/*.{vue,js}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Inter Variable"', 'Inter', 'ui-sans-serif', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'sans-serif'],
      },
      colors: {
        slate: {
          50: '#f8faf7', 100: '#f3f6f1', 200: '#e8eee5', 300: '#d3ddcf', 400: '#9aa997',
          500: '#586656', 600: '#445143', 700: '#334033', 800: '#1f2c22', 900: '#14201a', 950: '#0c140f',
        },
        green: {
          50: '#effaf2', 100: '#d7f3df', 200: '#b1e5c2', 300: '#7fd0a0', 400: '#4ab87b',
          500: '#2a9d5f', 600: '#1e8049', 700: '#19663c', 800: '#165132', 900: '#12422a',
        },
        amber: { 50: '#fffbeb', 100: '#fef3c7', 400: '#fbbf24', 500: '#f59e0b', 700: '#b45309' },
      },
      boxShadow: {
        card: '0 1px 2px rgb(20 32 26 / 0.05), 0 4px 14px rgb(20 32 26 / 0.06)',
        lift: '0 2px 4px rgb(20 32 26 / 0.06), 0 12px 28px rgb(20 32 26 / 0.12)',
      },
      borderRadius: { xl: '0.875rem', '2xl': '1.125rem' },
    },
  },
  plugins: [],
}
