declare module '@qiun/ucharts' {
  export default class UCharts {
    constructor(options: Record<string, unknown>)
    getCurrentDataIndex(event: { changedTouches: { x: number; y: number }[] }): { index: number | number[] }
  }
}
