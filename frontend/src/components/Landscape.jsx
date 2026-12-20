import React from "react";

// Each layer uses the same coordinates as the mascot's rock, including on mobile.
function Palm({ x, y, size, flip = 1 }) {
  return <g transform={`translate(${x} ${y}) scale(${size * flip} ${size})`}>
    <path d="M-16 0 Q35-103 0-199 Q55-129 12 0Z"/>
    <g transform="translate(0 -194)">
      {[[-154,.7],[-117,.9],[-77,1.15],[-38,1],[-10,1.02],[30,1],[68,.8],[109,.75]].map(([r,s]) =>
        <path key={r} transform={`rotate(${r}) scale(${s})`} d="M0 0Q64-66 115 14Q94 1 85 0L72-13L78-1L55-3L46-14L49-3L31-3L24-9L25-3Z"/>)}
    </g>
  </g>;
}

function Fern({x, y, s, rotate = 0}) {
  return <g transform={`translate(${x} ${y}) rotate(${rotate}) scale(${s})`}>
    <path d="M0 0Q-4-65 12-120Q5-72 4 0Z"/>
    {Array.from({length:8}, (_,i) => <g key={i} transform={`translate(${i*i*.13} ${-14-i*13}) scale(${1-i*.1})`}>
      <path d="M1 3Q-30-4-41-33Q-9-25 1 3M1-4Q22-40 45-39Q29-15 1-4"/>
    </g>)}
  </g>;
}

function Bush({x, y, s, tilt = 0}) {
  return <g transform={`translate(${x} ${y}) rotate(${tilt}) scale(${s})`}>
    {[-71,-49,-28,0,25,51,76].map((r,i)=>
      <path key={r} transform={`rotate(${r}) scale(${[.6,1,.73,1,.77,.91,.5][i]})`}
        d="M0 0Q-39-63 3-106Q25-62 16-46L5-36L13-39Q14-28 0 0"/>)}
  </g>;
}

// Keep the artwork in the margins, with the open valley behind the workspace.
export const Grassland = React.memo(function Grassland() {
  return <div className="grassland" aria-hidden="true">
    <svg viewBox="0 0 1600 880" preserveAspectRatio="none">
      <defs>
        <linearGradient id="valley" x1="0" y1="0" x2="1" y2="0">
          <stop stopColor="white"/>
          <stop offset=".13" stopColor="white" stopOpacity=".12"/>
          <stop offset=".23" stopColor="white" stopOpacity="0"/>
          <stop offset=".77" stopColor="white" stopOpacity="0"/>
          <stop offset=".87" stopColor="white" stopOpacity=".12"/>
          <stop offset="1" stopColor="white"/>
        </linearGradient>
        <mask id="valley-mask"><rect width="1600" height="880" fill="url(#valley)"/></mask>
      </defs>
      <g mask="url(#valley-mask)">
        <g fill="var(--far)" opacity=".65">
          <path d="M0 282L90 380L166 360L320 540L480 600V890H0ZM1600 225L1530 321L1490 318L1368 437L1300 462L1040 582V890H1600Z"/>
          <Palm x={25} y={525} size={1.34} flip={-1}/>
          <Palm x={1510} y={518} size={.76}/>
        </g>
        <path fill="var(--middle)" opacity=".86" d="M0 466Q119 496 245 570T600 710V890H0ZM1600 390Q1510 409 1394 516T1040 648V890H1600Z"/>
        <g fill="var(--ridge)">
          <Palm x={1568} y={655} size={1.22}/>
          <Palm x={120} y={702} size={.6} flip={-1}/>
          <path d="M0 556Q145 562 243 676T600 790V890H0ZM1600 575Q1491 576 1394 650T1080 767V890H1600Z"/>
          <Bush x={86} y={610} s={.5}/><Bush x={1502} y={623} s={.65}/>
        </g>
        <g fill="var(--jungle)">
          <Bush x={0} y={768} s={1.7}/><Fern x={65} y={810} s={1.3} rotate={26}/>
          <Bush x={1554} y={795} s={1.21}/><Fern x={1465} y={822} s={.96} rotate={-39}/>
          <path d="M0 719Q113 747 179 804T480 860V890H0ZM1600 707Q1512 726 1415 788T1120 871V890H1600Z"/>
        </g>
      </g>
      <g fill="var(--foreground)">
        <Bush x={-20} y={902} s={1.87}/><Fern x={29} y={929} rotate={45} s={1.26}/>
        <Bush x={1610} y={920} s={1.95}/><Fern x={1578} y={906} s={1.36} rotate={-33}/>
      </g>
      <g fill="var(--ridge)">
        <Bush x={68} y={900} s={.65}/><Bush x={1555} y={930} s={1.14}/>
      </g>
      <g fill="var(--accent)">
        <Bush x={34} y={856} s={.42}/><Bush x={1517} y={876} s={.36} tilt={-13}/>
      </g>
    </svg>
  </div>;
});

export default function Landscape() {
  return <div className="landscape" aria-hidden="true">
    <svg viewBox="0 0 1440 360" preserveAspectRatio="none">
      <defs>
        <linearGradient id="mist" x1="0" y1="0" x2="0" y2="1">
          <stop stopColor="var(--sky)" stopOpacity="0"/>
          <stop offset="1" stopColor="var(--sky)" />
        </linearGradient>
        <linearGradient id="sun" x1="0" y1="0" x2="0" y2="1">
          <stop stopColor="var(--accent)" />
          <stop offset="1" stopColor="var(--sunset)"/>
        </linearGradient>
        <path id="cloud" d="M0 0Q5-6 25-6Q33-21 51-15C56-48 112-51 122-14Q144-18 152-5Q190-4 197 0Z"/>
        <path id="bird" d="M0 0Q15-1 21 6Q26-3 42-4Q27 2 22 12Q14 4 0 0"/>
      </defs>
      <rect width="1440" height="360" fill="url(#mist)"/>
      <circle cx="1140" cy="157" r="76" fill="url(#sun)" className="sun-disc"/>
      <g className="stars" fill="var(--cream)">
        {[[385,107],[287,71],[947,45],[1078,40],[1230,80],[856,274],[138,38],[118,167],[783,18]].map(([x,y])=>
          <path key={x} transform={`translate(${x} ${y})`} d="M0-6L1-1L5 0L1 1L0 6L-1 1L-5 0L-1-1Z"/>)}
      </g>
      <g fill="var(--cloud)" className="clouds">
        <use href="#cloud" transform="translate(168 115) scale(1.2 .9)"/>
        <use href="#cloud" transform="translate(372 170) scale(.65 .53)"/>
        <use href="#cloud" transform="translate(952 164) scale(.98 .7)"/>
        <use href="#cloud" transform="translate(1175 116) scale(.8 .68)"/>
      </g>
      <g fill="var(--jungle)" className="birds">
        <use href="#bird" transform="translate(990 98) rotate(-15) scale(.74)"/>
        <use href="#bird" transform="translate(1033 74) rotate(6) scale(.52)"/>
        <use href="#bird" transform="translate(1046 117) scale(.42)"/>
        <use href="#bird" transform="translate(390 71) rotate(10) scale(.52)"/>
        <use href="#bird" transform="translate(426 87) rotate(-6) scale(.35)"/>
      </g>
      <path fill="var(--far)" d="M0 155L95 103L160 136L209 129L304 205L364 177L392 188L426 216L459 224L515 263L636 309L767 293L902 249L968 202L989 206L1035 187L1098 221L1203 145L1285 196L1440 135V360H0Z"/>
      <path fill="var(--middle)" d="M0 159L184 213L245 204L314 225L371 219L448 251L493 259Q625 317 793 328L986 267L1041 243L1087 232L1124 210L1159 205L1248 156L1280 157L1312 130L1363 110L1440 103V360H0Z"/>
      <g fill="var(--ridge)">
        <Palm x={1240} y={274} size={.5} flip={-1}/><Palm x={1195} y={292} size={.32}/>
        <Palm x={1110} y={290} size={.23}/><Palm x={388} y={284} size={.34}/>
        <path d="M0 230L125 172Q235 256 312 246T494 290T681 331L855 328Q955 305 1008 286T1114 270T1236 230L1322 182L1440 198V360H0Z"/>
        {Array.from({length:32},(_,i)=>{
          const x=i*45;
          return <Bush key={i} x={x} y={358-Math.pow(Math.abs(x-720)/720,1.65)*166} s={.28+Math.sin(i*45)*.09} />;
        })}
      </g>
      <path fill="var(--sky)" opacity=".42" d="M423 292Q639 319 870 302Q716 317 815 320L993 323L879 346H540L620 331L485 324L604 317Z"/>
      <g fill="var(--jungle)">
        <Palm x={12} y={329} size={1.15} flip={-1}/>
        <Palm x={1340} y={331} size={.89} />
        <Palm x={1448} y={324} size={1.22}/>
        <Bush x={127} y={312} s={.94}/><Bush x={26} y={280} s={1.07}/>
        <Bush x={1392} y={294} s={1.03}/><Bush x={1260} y={327} s={.63}/>
        <Fern x={1165} y={348} rotate={-38} s={.76}/>
        <Bush x={395} y={349} s={.62}/><Bush x={1011} y={369} s={.5}/>
        <path d="M0 265Q250 305 378 310T643 357H803Q940 336 1124 306T1440 245V360H0Z"/>
      </g>
      <path fill="var(--rock)" d="M62 318L123 298L168 287L333 286L370 296L393 332L417 360H53Z"/>
      <path fill="var(--foreground)" opacity=".55" d="M105 329L189 312L286 318L324 308L359 312L344 320L363 342L279 335L222 360H63Z"/>
      <path fill="var(--ledge)" d="M98 307L156 286Q207 279 319 284L371 295L348 304L299 303L273 308L194 303L158 309Z"/>
      <g fill="var(--foreground)">
        <Bush x={12} y={327} s={1.32}/><Bush x={115} y={358} s={.76} tilt={12}/>
        <Fern x={55} y={342} s={1.3} rotate={35}/><Fern x={330} y={372} s={.75} rotate={30}/>
        <Bush x={463} y={382} s={.53}/><Bush x={1074} y={375} s={.47}/>
        <Bush x={1282} y={351} s={.91}/><Bush x={1417} y={346} s={1.63}/>
        <Fern x={1232} y={370} s={1.1} rotate={-38}/>
        <path d="M0 310Q95 314 159 333T355 335Q457 331 550 350T850 353Q1090 334 1135 325T1440 280V360H0Z"/>
      </g>
      <g fill="var(--ridge)">
        <Fern x={29} y={374} s={.93} rotate={42}/><Bush x={176} y={381} s={.62}/>
        <Bush x={1355} y={375} s={.8}/><Fern x={1422} y={370} s={1.12} rotate={-26}/>
      </g>
      <g fill="var(--accent)">
        <Bush x={110} y={338} s={.34} tilt={16}/><Bush x={1328} y={346} s={.41} tilt={-22}/>
        <Bush x={1140} y={353} s={.26} tilt={-12}/><Bush x={376} y={356} s={.23}/>
      </g>
    </svg>
    <span className="perch hero-perch" data-perch="hero" />
  </div>;
}
