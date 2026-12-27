// Synthetic input adapter, no side effects, no networking.
type Fixture = {distanceTenths:number;located:boolean;mode:string};
let current: Fixture;
function setFixture(f: Fixture) { current=f; }

