// Synthetic quote fixture; no real business data or configuration.
async function deliveryQuoteFor(_db: unknown, _input: unknown) {
  const d = current.distanceTenths;
  if (!current.located) return {status:"unknown",lowCents:null,highCents:null,feeCents:null};
  if (d > 200) return {status:"out_of_area",lowCents:null,highCents:null,feeCents:null};
  const fee = d <= 50 ? {lowCents:1000,highCents:1500}
    : d <= 100 ? {lowCents:1500,highCents:2000}
    : {lowCents:1500 + 5*(d-100),highCents:2000 + 10*(d-100)};
  const lowCents = Math.max(fee.lowCents,current.mode==="override" ? 4000 : 0);
  return {status:"ok",
    lowCents,
    highCents: fee.highCents,
    feeCents:lowCents};
}
