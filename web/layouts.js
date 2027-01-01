// Where everything stands. Towns are data, and planTown turns one into terrain,
// props, standing room and walking routes without touching a canvas.
(() => {
  const W = 1120, H = 640, CELL = 8, COLS = W / CELL, ROWS = H / CELL;
  // Ground types used for walking and for finding places to work.
  const FREE = 0, WATER = 1, WALL = 2, TREE = 3, ROCK = 4, FRUIT = 5;
  const {random, noise} = Pixels;

  // Homes: x, y, size, roof, chimney, mirrored, later use (f: factory, t: tower, n: never replaced)
  const Layouts = {
    River: {
      rivers: [[404,-10,24, 392,34,22, 370,66,20, 372,98,18, 412,134,20, 436,160,24, 444,190,28, 418,234,29, 426,270,30,
        456,306,35, 486,340,36, 494,394,38, 490,434,40, 506,470,46, 560,506,54, 628,548,64, 664,590,72, 672,660,76]],
      seas: [[842,582, 866,570, 932,558, 990,538, 1028,510, 1060,468, 1092,422, 1140,372, 1140,660, 640,660, 660,596, 760,604]],
      roads: [[13, -20,258, 76,256, 216,228, 294,268, 426,266, 620,326, 710,294, 800,230, 930,194, 1140,212],
        [10, 100,-20, 134,78, 210,114, 216,228, 332,330, 442,328, 502,210, 568,136, 680,-20],
        [9, 350,76, 314,122, 298,210, 254,332, 176,414, 108,456, -20,448],
        [12, 90,670, 108,564, 204,500, 320,440, 446,416, 550,416, 610,328, 608,200, 568,126, 650,-20],
        [9, 586,108, 708,152, 736,186, 710,294, 740,406, 854,470, 938,498, 1010,434, 1140,384],
        [10, 936,188, 916,248, 942,328, 892,382, 854,470, 772,466, 716,504, 624,476, 556,412],
        [8, 300,444, 386,506, 478,534, 520,670], [8, 670,296, 844,308, 942,328, 1010,434],
        [8, 528,412, 478,306, 476,234, 564,174], [8, 188,214, 106,152, 54,28],
        [8, 716,500, 738,574, 800,586], [7, 148,560, 230,600, 330,590, 430,520]],
      places: {Orchards: [196,218,60,30], Woodlands: [566,118,64,34], Quarry: [934,194,80,36],
        Market: [326,446,88,46], Commons: [620,332,88,46], Harbor: [896,500,110,42]},
      bridges: [[426,268,50], [492,416,56]],
      decks: [[784,556,784,622,11], [912,544,912,614,11], [1002,520,1002,574,11]],
      cliffs: [[800,0,330,112]], mine: [948,110],
      orchard: [66,62,6,4,27,31], fields: [[-6,286,106,76,1], [112,286,66,52,0], [-6,370,106,56,0], [110,350,66,58,1],
        [252,566,104,46,1], [392,548,64,34,0]],
      forests: [[-8,0,52,140,16], [106,-6,236,40,30], [260,0,62,100,16], [440,-6,110,44,14], [660,-8,130,64,24],
        [700,60,60,50,8], [462,150,30,40,5], [1062,240,60,130,22], [0,520,46,140,8], [-8,622,140,40,12],
        [150,622,210,30,18], [530,560,50,100,10], [360,600,50,50,7], [620,430,28,28,3], [0,150,40,70,7], [748,234,34,30,3]],
      hall: [622,268], fountain: [634,394], windmill: [60,482], granary: [142,484], mill: [404,366], bathhouse: [712,380],
      stoneworks: [1012,128], nursery: [538,52], irrigation: [342,166], lighthouse: [1076,484], memorial: [56,540],
      timber: [[498,92],[470,96],[500,202],[670,88]], stone: [[846,150],[862,142],[874,152],[838,164]],
      stalls: [[300,398,'#f35430','#a63622'],[362,404,'#f4b12c','#b76225'],[418,484,'#339988','#1e635d'],
        [200,466,'#4594b7','#285373'],[284,528,'#f8b534','#b76225'],[350,530,'#ef4d31','#a63622'],[238,540,'#8c62a8','#553968']],
      boats: [[1066,600,21],[842,626,13],[728,622,13],[968,618,12]], ship: [1058,612],
      lots: [[270,164,'l','red',1,1],[914,440,'l','red',1,0,'t'],[318,322,'l','thatch',1,0,'f'],[794,202,'l','thatch',1,1,'t'],
        [674,488,'m','red',1,0,'n'],[238,382,'m','red',0,1],[600,440,'s','blue',0,1],[336,238,'m','blue',0,0,'n'],[818,420,'m','blue'],
        [148,540,'m','blue',1,0,'n'],[794,362,'l','red',1,1,'t'],[88,234,'m','thatch',0,1,'n'],[880,276,'m','blue',0,0,'t'],
        [624,72,'s','thatch',1,0,'n'],[998,398,'m','green',0,1,'t'],[210,592,'s','green'],[520,260,'s','blue'],
        [1006,266,'m','red',0,1],[430,628,'m','red',1,1,'f'],[556,52,'m','green',0,1,'n'],[1034,354,'m','blue',0,0,'f'],
        [872,370,'s','thatch',0,0,'t'],[478,594,'m','red'],[776,286,'m','red',0,1,'t'],[738,442,'s','green'],
        [768,540,'m','blue',0,0,'f'],[546,614,'m','thatch',0,0,'n'],[390,590,'s','blue',0,1],[1064,176,'m','thatch',0,0,'f'],
        [700,112,'s','green',0,1,'n'],[304,616,'m','thatch',1],[1086,436,'s','red',0,1]],
      extra: [[1,'arches',0,78,[8,17],1.5],[1,'arches',560,596,[6,23],1.5],[2,'rampart',70,534,[56,11,0]],[2,'rampart',822,122,[50,12,1]],
        [2,'rampart',1010,240,[58,11,-1]],[4,'dish',884,96,[]],[5,'dish',1062,318,[]],[5,'turbine',96,96,[34]],[5,'turbine',168,60,[38]]],
      solar: [[12,328],[62,328],[12,350],[62,350],[258,584],[308,584]],
      poles: [[8,244,86,242,164,228],[504,304,558,310],[624,480,702,514,764,488],[898,326,964,326,1026,362]],
      cars: [[13,-20,250,76,248,216,220,294,260,426,260,620,318,710,286,800,222,930,186,1140,204]],
      rail: [386,592,424], pad: [752,280], sheep: [[210,300],[236,312],[1030,304],[1060,322]], hens: [[300,340],[128,548],[826,440],[690,500]],
      lines: [[366,240,26],[846,424,24],[120,228,22],[1040,274,24],[508,604,24]], wells: [[214,352],[838,316],[770,410]],
    },
    Plains: {
      rivers: [[-20,196,24, 140,180,22, 262,246,25, 252,366,26, 360,438,27, 516,402,28, 600,304,28, 738,268,30, 846,346,32,
        836,466,34, 936,556,40, 1140,592,48]],
      roads: [[13, 130,96, 300,128, 416,310, 556,350, 700,436, 842,412, 976,482, 1140,440], [11, 300,128, 620,150, 960,186, 1140,170],
        [11, 170,452, 208,334, 252,318, 416,316], [9, 960,186, 1000,330, 976,482], [9, 700,436, 660,520, 420,560, 170,456, -20,430],
        [8, 660,520, 700,670], [8, 130,96, 60,-20], [8, 700,240, 740,150], [9, 170,456, 120,670]],
      places: {Orchards: [168,456,62,34], Woodlands: [130,98,62,32], Quarry: [958,188,78,34],
        Market: [420,314,82,42], Commons: [704,444,82,38], Harbor: [986,484,90,34]},
      bridges: [[568,352,58], [252,318,46], [842,412,54]], decks: [[1010,508,1010,570,11], [920,500,888,528,10]],
      cliffs: [[880,0,250,106]], mine: [986,104], orchard: [40,520,8,4,27,31],
      fields: [[350,36,150,70,1], [512,36,120,70,0], [644,36,150,70,1], [420,180,110,56,1], [610,176,92,54,0], [330,574,150,60,1],
        [494,580,120,56,0], [728,566,110,60,1]],
      forests: [[-6,-4,110,60,18], [180,-4,120,56,14], [1060,220,56,150,12], [-6,250,120,80,10], [300,470,90,30,5], [560,470,60,40,5]],
      hall: [702,392], fountain: [728,500], windmill: [566,154], granary: [350,268], mill: [300,416], bathhouse: [776,400],
      memorial: [80,336], timber: [[204,104],[60,110]], stone: [[884,166],[1040,176]],
      stalls: [[384,274,'#f35430','#a63622'],[446,270,'#f4b12c','#b76225'],[496,306,'#339988','#1e635d'],[356,344,'#4594b7','#285373']],
      boats: [[1070,574,14],[960,596,12]], ship: [1076,600],
      lots: [[640,540,'l','thatch',1],[330,204,'l','thatch',1,1],[610,420,'m','thatch',0,1],[1040,402,'m','thatch'],[100,404,'m','thatch',1],
        [902,424,'m','thatch',0,1,'t'],[786,522,'m','red',1],[250,72,'m','thatch'],[880,284,'l','thatch',1,0,'t'],[506,252,'m','thatch',0,1],
        [240,532,'m','red',1,0,'f'],[1064,330,'m','thatch',0,0,'t'],[580,250,'s','thatch'],[230,404,'s','thatch',0,1],[820,232,'m','red',1,0,'f'],
        [1080,500,'s','thatch'],[660,570,'m','thatch',1,1],[880,140,'m','thatch',0,0,'t'],[960,270,'m','blue',0,1,'t'],[56,470,'s','red'],
        [1060,250,'s','thatch',1],[720,214,'s','thatch',0,1],[270,600,'m','thatch',1]],
      extra: [[2,'rampart',880,122,[44,12,1]],[4,'dish',1080,120,[]],[5,'turbine',330,170,[40]],[5,'turbine',830,170,[44]],[5,'turbine',250,150,[36]]],
      solar: [[430,226],[480,226],[616,220]], poles: [[620,132,700,146,790,166]], sheep: [[560,268],[486,232],[60,300],[690,560]],
      hens: [[600,560],[356,222],[112,420]], lines: [[580,520,24],[1068,410,22]], wells: [[650,392],[210,496]],
    },
    Forest: {
      rivers: [[610,-20,17, 590,70,18, 612,160,20, 580,250,24], [450,390,24, 370,456,24, 330,540,26, 296,670,30]],
      lakes: [[566,322,164,84]],
      roads: [[11, 170,334, 300,286, 420,202, 598,130, 880,146, 1140,120], [11, 170,334, 260,440, 372,466, 640,474, 790,430, 804,336],
        [10, 804,336, 860,240, 880,146], [9, 200,132, 260,220, 300,286], [9, 804,336, 960,360, 1140,330], [8, 640,474, 700,560, 660,670],
        [8, 960,360, 980,500, 900,670], [8, 170,334, 60,360, -20,330], [8, 260,440, 160,560, 150,670]],
      places: {Orchards: [168,336,66,36], Woodlands: [880,150,64,34], Quarry: [204,140,70,32],
        Market: [424,196,78,38], Commons: [812,336,82,44], Harbor: [640,470,86,32]},
      bridges: [[600,130,42], [376,464,46]], decks: [[396,330,746,330,10], [610,446,610,400,10], [690,442,690,404,10]],
      cliffs: [[90,0,250,84]], mine: [214,82], orchard: [52,232,6,3,27,30], fields: [[1000,392,96,56,0],[56,430,100,54,1]],
      forests: [[-6,90,80,130,30], [350,-4,220,100,48], [640,0,200,96,44], [960,-4,160,96,40], [960,150,170,150,46], [650,170,140,70,18],
        [-6,480,130,160,44], [180,490,110,150,24], [380,520,240,120,56], [720,520,160,120,38], [1000,470,130,170,44], [300,330,70,60,8], [250,60,80,60,8]],
      hall: [812,282], fountain: [840,402], windmill: null, granary: [344,196], mill: [312,508], bathhouse: [884,342],
      memorial: [854,480], timber: [[950,150],[930,170],[820,140],[960,130]], stone: [[140,120],[270,150]],
      stalls: [[390,158,'#f35430','#a63622'],[450,156,'#f4b12c','#b76225'],[492,190,'#339988','#1e635d']],
      boats: [[520,296,12],[660,300,11]], ship: null,
      lots: [[900,320,'l','green',1],[470,250,'m','green',1,1],[250,340,'m','green',0,1],[740,392,'m','green',1],[720,500,'m','green',0,1],
        [120,406,'m','green',1],[960,420,'l','green',1,0,'t'],[330,244,'m','green'],[540,506,'m','green',1,1],[900,226,'m','green',0,0,'t'],
        [760,246,'s','green'],[320,430,'s','green',0,1],[860,440,'m','green',1,1,'t'],[520,150,'m','green'],[200,250,'s','green'],
        [940,500,'m','green',0,0,'f'],[480,494,'s','green',1],[680,152,'m','green',1,0,'t'],[90,300,'s','green'],[1060,300,'m','green',1,0,'t'],
        [220,540,'m','green',0,0,'f'],[440,110,'s','green',0,1],[1060,120,'m','green',1]],
      extra: [[2,'rampart',250,110,[40,12,1]],[4,'dish',316,110,[]],[5,'turbine',1040,460,[36]],[5,'dish',1096,364,[]]],
      solar: [[1012,430],[1056,430]], poles: [[700,148,780,152,846,152]], sheep: [], hens: [[930,330],[140,420]],
      lines: [[500,256,22],[770,398,22]], wells: [[270,300],[760,300]], pavilion: [571,330],
    },
    Mountains: {
      rivers: [[560,70,26, 556,170,24, 590,260,25, 566,340,26, 590,440,30, 640,540,40, 650,670,44]], lakes: [[660,562,150,50]], falls: [560,70,48],
      roads: [[11, 200,176, 380,196, 556,190, 760,176, 900,166, 1140,180], [12, 330,360, 566,352, 780,352, 960,350, 1140,370],
        [9, 200,176, 150,262, 330,360], [9, 900,166, 960,250, 860,350], [10, 330,360, 260,460, 200,540, 60,560, -20,540],
        [10, 780,352, 860,440, 870,530, 1000,560, 1140,550], [8, 200,540, 360,560, 470,540], [8, 60,560, 80,670]],
      places: {Orchards: [204,542,72,36], Woodlands: [900,170,66,34], Quarry: [204,174,76,34],
        Market: [334,362,80,38], Commons: [784,356,84,42], Harbor: [880,540,80,32]},
      bridges: [[556,190,46], [568,352,48]], decks: [[810,560,752,560,10], [830,580,780,600,9]],
      cliffs: [[-6,0,1140,96]], mine: [214,98], ledges: [[0,470,262,26,[[150,40],[384,34]]], [650,1120,254,26,[[958,46],[760,30]]],
        [0,470,436,24,[[270,46],[80,34]]], [700,1120,436,24,[[858,46],[1040,30]]]],
      orchard: [40,480,5,3,28,30], fields: [[330,476,120,48,0],[20,600,140,40,1],[960,470,130,48,1],[960,590,130,46,0]],
      forests: [[640,100,90,60,16], [980,100,140,60,24], [1040,210,80,34,10], [0,300,120,90,16], [380,110,110,50,14], [1030,300,90,50,10],
        [340,580,140,60,14], [880,590,60,44,6], [430,290,50,40,5]],
      hall: [784,300], fountain: [800,412], windmill: [1000,340], granary: [252,344], mill: [506,302], bathhouse: [860,372],
      memorial: [60,220], timber: [[960,190],[838,170]], stone: [[130,162],[284,186],[300,166],[270,206]],
      stalls: [[300,322,'#f35430','#a63622'],[366,320,'#f4b12c','#b76225'],[412,354,'#4594b7','#285373']],
      boats: [[690,592,12],[620,566,11]], ship: null,
      lots: [[700,344,'m','blue',1,1],[230,408,'m','blue',1],[880,320,'m','blue',0,0,'t'],[420,416,'m','blue',0,1],[940,540,'l','blue',1,0,'f'],
        [310,150,'m','blue',1],[1000,410,'m','blue',0,0,'t'],[140,352,'m','blue',1,1],[290,582,'m','blue'],[700,416,'m','blue',1,0,'t'],
        [820,206,'m','blue',0,1],[90,150,'m','blue',1,0,'f'],[760,490,'m','blue',1],[940,410,'s','blue',0,1,'t'],[1080,410,'m','blue',1,0,'t'],
        [440,234,'s','blue'],[700,212,'m','blue',1,1,'t'],[360,240,'s','blue',1],[1010,216,'m','blue'],[60,420,'s','blue',0,1],[410,560,'m','blue',1],
        [70,520,'s','blue'],[1060,520,'s','blue']],
      extra: [[2,'rampart',760,128,[58,12,1]],[4,'dish',480,120,[]],[5,'turbine',420,120,[36]],[5,'turbine',1090,116,[40]]],
      solar: [[966,512],[1012,512]], poles: [[640,362,700,364],[880,360,960,362,1040,374]], sheep: [[90,330],[1060,330],[420,488]],
      hens: [[270,402]], lines: [[736,350,22],[460,424,20]], wells: [[460,378],[980,560]],
    },
    Volcano: {
      seas: [[-20,392, 70,410, 130,470, 190,512, 320,540, 420,590, 460,670, -20,670]],
      lava: [[846,104,12, 850,160,12, 880,230,13, 930,300,15, 940,380,15, 900,470,16, 930,560,18, 960,670,20], [850,150,8, 790,206,7, 770,250,6]],
      roads: [[11, 330,150, 520,190, 640,340, 650,520, 700,670], [11, 330,150, 380,320, 640,340, 800,350, 940,340, 1140,320],
        [10, 380,320, 270,430, 240,470], [9, 520,190, 660,160, 760,150], [9, 650,520, 440,480, 290,450], [8, 330,150, 160,130, -20,150],
        [8, 160,130, 120,300, 200,400], [8, 1040,330, 1060,500, 1040,670]],
      places: {Orchards: [652,512,78,38], Woodlands: [330,150,66,34], Quarry: [690,160,72,32],
        Market: [384,316,82,40], Commons: [640,346,84,44], Harbor: [244,456,70,30]},
      bridges: [[942,342,44]], decks: [[190,488,120,536,10], [270,496,250,560,10]],
      cliffs: [[560,0,570,104]], cone: [846,116], mine: [668,102], orchard: [560,556,6,2,28,34],
      fields: [[730,420,100,52,0],[500,410,96,46,1],[740,560,110,48,1]],
      forests: [[-6,-4,320,90,22], [360,-4,180,90,12], [0,190,90,150,12], [180,220,130,70,8], [1000,130,120,120,14], [470,560,80,70,8], [1080,360,40,240,10]],
      hall: [640,290], fountain: [662,404], windmill: null, granary: [308,300], mill: null, bathhouse: [560,330],
      memorial: [150,80], timber: [[394,160],[270,130]], stone: [[620,140],[760,176],[610,170]],
      stalls: [[352,276,'#f35430','#a63622'],[414,274,'#f4b12c','#b76225'],[462,308,'#339988','#1e635d']],
      boats: [[80,560,15],[180,590,12],[310,600,11]], ship: [90,602],
      lots: [[730,330,'l','red',1,0,'t'],[270,214,'m','red',1],[460,240,'m','red',0,1],[1030,290,'l','red',1,0,'f'],[330,400,'m','red',1,1],[560,420,'m','red'],
        [730,500,'m','red',1,1,'t'],[190,170,'m','red',0,0,'f'],[540,270,'m','red',1,0,'t'],[860,330,'s','red'],[1000,400,'m','red',0,1,'t'],[160,330,'m','red',1],
        [440,420,'s','red'],[580,190,'m','red',1,1],[800,420,'m','red',0,0,'t'],[240,100,'s','red',1],[1090,410,'s','red'],[420,120,'m','red'],[790,300,'s','red',0,1],
        [570,540,'m','red',1],[60,130,'s','red'],[1010,520,'m','red',1,0,'f'],[390,520,'s','red',0,1]],
      extra: [[2,'rampart',500,150,[50,12,1]],[4,'dish',1090,300,[]],[5,'turbine',60,240,[38]],[5,'dish',470,140,[]]],
      solar: [[506,450],[552,450]], poles: [[700,356,780,360,850,362]], sheep: [], hens: [[300,406],[700,340]],
      lines: [[590,426,22]], wells: [[480,350],[1080,350]],
    },
    Snow: {
      rivers: [[330,-20,15, 300,90,16, 306,200,17, 350,320,18, 470,400,20, 560,430,22]], ice: [[770,474,262,112]],
      roads: [[11, 150,140, 306,204, 480,256, 700,226, 960,180, 1140,190], [11, 480,256, 540,330, 700,350, 770,380],
        [10, 170,440, 220,300, 306,204], [9, 960,180, 1010,300, 980,390], [9, 170,440, 340,480, 480,520], [8, 170,440, 60,480, -20,460],
        [8, 480,256, 440,120, 470,-20], [8, 170,440, 180,670]],
      places: {Orchards: [174,440,70,36], Woodlands: [152,146,66,34], Quarry: [956,184,78,34],
        Market: [704,230,82,38], Commons: [484,256,84,42], Harbor: [772,440,120,44]},
      bridges: [[306,204,42]], decks: [[680,344,700,390,11]],
      cliffs: [[860,0,270,104]], mine: [980,102], orchard: [50,336,5,3,28,30], fields: [[40,500,100,52,1],[210,520,110,50,0]],
      forests: [[-6,-4,270,90,44], [0,180,110,120,24], [350,0,80,80,12], [560,-4,260,110,46], [1040,220,90,170,28], [-6,570,140,70,18],
        [340,540,170,100,34], [360,350,50,60,5], [1050,560,70,80,12], [220,600,100,40,10], [560,610,420,34,30]],
      hall: [484,200], fountain: [510,312], windmill: null, granary: [628,214], mill: [366,268], bathhouse: [570,280],
      memorial: [430,456], timber: [[220,150],[86,150]], stone: [[884,170],[1030,196]],
      stalls: [[672,190,'#f35430','#a63622'],[734,188,'#f4b12c','#b76225'],[784,222,'#4594b7','#285373']],
      boats: [], ship: null, huts: [[640,470],[860,430],[920,490],[740,510],[830,540]], holes: [[672,478],[888,440],[892,502],[770,516],[802,546],[710,450],[826,462]],
      lots: [[410,196,'m','blue',1,1],[570,212,'m','red',1],[800,280,'l','red',1,0,'t'],[250,380,'m','blue',1],[620,310,'m','blue',0,1],[90,420,'m','red',1],
        [880,250,'m','blue',1,0,'t'],[230,250,'m','red',1,1],[900,340,'m','red',0,0,'t'],[380,130,'s','blue',1],[720,310,'m','blue',1,0,'t'],[270,470,'m','red'],
        [1060,270,'m','blue',1,0,'f'],[560,140,'m','red',0,1],[430,330,'m','blue',1],[1010,366,'m','red',1,1,'t'],[840,170,'s','blue'],[120,240,'s','red',1],
        [340,440,'s','blue',1],[60,560,'m','blue',0,0,'f'],[660,150,'m','red',1],[1090,350,'s','red'],[230,580,'s','blue',1]],
      extra: [[2,'rampart',800,126,[50,12,1]],[4,'dish',1090,130,[]],[5,'turbine',500,100,[38]],[5,'turbine',360,130,[34]]],
      solar: [[216,560],[262,560]], poles: [[560,240,630,246],[770,240,850,236]], sheep: [], hens: [],
      lines: [], wells: [[540,350],[150,390]],
    },
    Coast: {
      seas: [[-40,-40, 1160,-40, 1160,680, -40,680]],
      land: [[560,300,186,118], [186,208,160,112], [250,508,166,92], [934,168,152,112], [868,486,186,96], [540,66,136,54], [1090,360,60,50], [50,402,86,50], [330,40,70,34]],
      roads: [[12, 186,220, 380,266, 560,308, 716,256, 930,190], [11, 560,308, 700,380, 870,478], [10, 250,500, 440,388, 560,308],
        [9, 186,220, 226,330, 250,500], [9, 540,82, 556,200, 560,308], [9, 930,190, 902,330, 870,478]],
      places: {Orchards: [186,222,62,34], Woodlands: [540,78,62,26], Quarry: [930,198,72,32],
        Market: [250,506,80,38], Commons: [560,312,84,44], Harbor: [866,484,96,38]},
      bridges: [], decks: [[330,248,402,272,11], [716,262,812,226,11], [686,366,756,416,11], [380,440,446,386,11], [214,302,234,432,11], [548,108,554,200,11],
        [914,262,892,408,11], [960,540,960,610,11], [800,546,800,612,11], [716,474,650,470,10]],
      cliffs: [[850,60,180,84]], mine: [918,144], orchard: [110,130,6,3,27,30], fields: [[196,546,96,34,1],[470,350,84,40,0]],
      forests: [[60,150,40,120,8], [240,130,80,40,8], [440,40,60,30,8], [600,40,50,40,7], [420,220,60,60,8], [640,220,70,60,8], [120,470,40,70,7], [340,480,60,60,6],
        [1020,150,50,80,7], [960,430,80,40,6], [780,430,50,40,5], [1060,340,60,40,6], [300,24,60,30,6]],
      hall: [560,262], fountain: [584,372], windmill: [140,540], granary: [320,524], mill: null, bathhouse: [630,300],
      memorial: [58,404], timber: [[600,86],[470,84]], stone: [[860,190],[1000,216]],
      stalls: [[220,462,'#f35430','#a63622'],[282,460,'#f4b12c','#b76225'],[330,494,'#339988','#1e635d']],
      boats: [[1040,590,18],[740,560,13],[430,480,12],[760,120,13],[136,346,12]], ship: [1060,596], lighthouse: [1100,352],
      lots: [[486,300,'m','blue',1,1],[650,350,'m','blue',1],[250,186,'m','blue'],[940,500,'l','blue',1,0,'t'],[190,570,'m','blue',0,1],[1000,250,'m','blue',1],
        [780,500,'m','blue',0,0,'t'],[118,250,'m','blue',1,1],[500,220,'m','blue',0,0,'t'],[160,480,'s','blue'],[620,240,'m','blue',1,1,'t'],[880,552,'m','blue',1],
        [230,284,'s','blue',0,1],[610,380,'s','blue'],[1010,470,'m','blue',1,0,'f'],[820,430,'s','blue',0,1],[860,250,'s','blue',1],[340,570,'m','blue',1,0,'f'],
        [150,294,'s','blue'],[480,390,'m','blue',0,0,'t'],[590,56,'s','blue',1],[1020,190,'s','blue'],[480,60,'s','blue']],
      extra: [[4,'dish',1030,140,[]],[5,'turbine',340,46,[34]],[5,'turbine',1070,376,[36]],[5,'turbine',376,44,[30]]],
      solar: [[202,574],[248,574]], poles: [[620,330,690,360]], sheep: [], hens: [[290,560]],
      lines: [[520,308,22],[680,346,20]], wells: [[520,350],[900,440]],
    },
  };

  const SIZE = {s: [18, 17], m: [24, 19], l: [32, 21]};
  const homeWidth = size => SIZE[size][0] + 2 * Math.round((Math.round(SIZE[size][1] * .77) + 2) * .69);

  // Terrain is the slow part and only depends on the layout, so one is kept.
  let kept;
  function* terrain(biome) {
    if (kept?.biome === biome) return kept;
    const L = Layouts[biome], size = W * H;
    const water = new Float32Array(size).fill(-60), road = new Float32Array(size).fill(-60);
    const lava = L.lava && new Float32Array(size).fill(-60), ice = L.ice && new Float32Array(size).fill(-60);
    const wobX = new Float32Array(size), wobY = new Float32Array(size);
    for (let y = 0; y < H; y++) {
      for (let x = 0; x < W; x++) {
        const i = y * W + x, fine = noise(x, y, 7) - .5;
        wobX[i] = (noise(x, y, 26) - .5) * 15 + fine * 5;
        wobY[i] = (noise(x + 300, y + 90, 24) - .5) * 13 - fine * 5;
      }
      if (y % 48 === 47) yield;
    }
    function* stroke(field, pts, width, wobble) {
      for (let k = 0; k + 5 < pts.length; k += 3) {
        const [x0, y0, r0, x1, y1, r1] = pts.slice(k, k + 6);
        const pad = Math.max(r0, r1) + (width === undefined ? 34 : 14);
        const dx = x1 - x0, dy = y1 - y0, len = dx * dx + dy * dy || 1;
        const left = Math.max(0, Math.floor(Math.min(x0, x1) - pad)), right = Math.min(W - 1, Math.max(x0, x1) + pad);
        const top = Math.max(0, Math.floor(Math.min(y0, y1) - pad)), bottom = Math.min(H - 1, Math.max(y0, y1) + pad);
        for (let y = top; y <= bottom; y++) for (let x = left; x <= right; x++) {
          const i = y * W + x, u = x + wobX[i] * wobble - x0, v = y + wobY[i] * wobble - y0;
          const t = Math.max(0, Math.min(1, (u * dx + v * dy) / len));
          const d = r0 + (r1 - r0) * t - Math.hypot(u - dx * t, (v - dy * t) * (width === undefined ? 1 : 1.3));
          if (d > field[i]) field[i] = d;
        }
        if (k % 9 === 0) yield;
      }
    }
    function* ellipse(field, [cx, cy, rx, ry], wobble, cut) {
      const pad = cut ? 150 : 26;
      const top = Math.max(0, Math.floor(cy - ry - pad)), bottom = Math.min(H - 1, cy + ry + pad);
      const left = Math.max(0, Math.floor(cx - rx - pad)), right = Math.min(W - 1, cx + rx + pad);
      for (let y = top; y <= bottom; y++) {
        for (let x = left; x <= right; x++) {
          const i = y * W + x;
          const d = (1 - Math.hypot((x + wobX[i] * wobble - cx) / rx, (y + wobY[i] * wobble - cy) / ry)) * Math.min(rx, ry);
          if (cut) field[i] = Math.min(field[i], -d);
          else if (d > field[i]) field[i] = d;
        }
        if (y % 64 === 63) yield;
      }
    }
    for (const pts of L.rivers || []) yield* stroke(water, pts, undefined, .55);
    for (const area of L.lakes || []) yield* ellipse(water, area, 1);
    for (const q of L.seas || []) {
      for (let y = 0; y < H; y++) {
        for (let x = 0; x < W; x++) {
          const i = y * W + x, u = x + wobX[i], v = y + wobY[i];
          let inside = false, near = 3600;
          for (let a = 0, b = q.length - 2; a < q.length; b = a, a += 2) {
            const ax = q[a], ay = q[a + 1], bx = q[b], by = q[b + 1];
            if ((ay > v) !== (by > v) && u < (bx - ax) * (v - ay) / (by - ay) + ax) inside = !inside;
            const dx = bx - ax, dy = by - ay;
            const t = Math.max(0, Math.min(1, ((u - ax) * dx + (v - ay) * dy) / (dx * dx + dy * dy)));
            const d = (u - ax - dx * t) ** 2 + (v - ay - dy * t) ** 2;
            if (d < near) near = d;
          }
          const d = Math.sqrt(near) * (inside ? 1 : -1);
          if (d > water[i]) water[i] = d;
        }
        if (y % 24 === 23) yield;
      }
    }
    for (const area of L.land || []) yield* ellipse(water, area, 1, true);
    for (const area of L.ice || []) yield* ellipse(ice, area, 1);
    for (const pts of L.lava || []) yield* stroke(lava, pts, undefined, .4);
    for (const [r, ...pts] of L.roads) {
      const q = [];
      for (let i = 0; i < pts.length; i += 2) q.push(pts[i], pts[i + 1], r);
      yield* stroke(road, q, 1, .35);
    }
    for (const area of Object.values(L.places)) yield* ellipse(road, area, .7);
    return kept = {biome, water, road, lava, ice};
  }

  const fifth = (value, limit) => Math.max(0, Math.min(5, Math.ceil(value / Math.max(1, limit) * 5)));

  globalThis.planTown = function* (world = {}, town = 'Alderfall') {
    const land = world.lands?.[town], biome = Layouts[land?.biome] ? land.biome : 'River';
    const L = Layouts[biome], capital = biome === 'River', level = land?.level ?? 1, tier = capital ? 6 : level;
    const era = Math.min(world.civ?.era ?? 0, capital ? 6 : Math.max(0, level - 1));
    const known = world.civ?.known;
    const has = (tech, stage) => tier >= stage && (known ? Object.hasOwn(known, tech) : era >= stage);
    const {water, road, lava, ice} = yield* terrain(biome);
    const rand = random(capital ? 3191 : 3791 * biome.charCodeAt(0) + biome.length);
    const int = (a, b) => Math.floor(rand() * (b - a + 1)) + a;
    const grid = new Uint8Array(COLS * ROWS), props = [], keep = [], doors = [];
    const at = (x, y) => Math.max(0, Math.min(H - 1, y | 0)) * W + Math.max(0, Math.min(W - 1, x | 0));

    for (let r = 0; r < ROWS; r++) for (let c = 0; c < COLS; c++) {
      const i = at(c * CELL + 4, r * CELL + 4);
      if (water[i] > -3 && !(ice?.[i] > 0) || lava?.[i] > -3) grid[r * COLS + c] = WATER;
    }
    // Frozen lakes stop open water where the ice starts.
    if (ice) for (let i = 0; i < water.length; i++) if (ice[i] > 0) water[i] = -60;
    yield;
    const fill = (x0, y0, x1, y1, type, only) => {
      for (let r = Math.max(0, Math.floor(y0 / CELL)); r <= Math.min(ROWS - 1, Math.floor(y1 / CELL)); r++)
        for (let c = Math.max(0, Math.floor(x0 / CELL)); c <= Math.min(COLS - 1, Math.floor(x1 / CELL)); c++)
          if (only === undefined || only.includes(grid[r * COLS + c])) grid[r * COLS + c] = type;
    };
    // [kind, x, y, arguments, options]. A footprint blocks walking and keeps trees away.
    function add(k, x, y, a = [], {foot, type = WALL, ...rest} = {}) {
      if (foot) {
        fill(x - foot[0], y - foot[1], x + foot[0], y, type, [FREE, TREE, WALL]);
        keep.push([x - foot[0] - 7, y - foot[1] - 6, x + foot[0] + 7, y + 9]);
        doors.push([x - foot[0] - 6, x + foot[0] + 6, y, y + 32]);
      }
      props.push({k, x, y, a, ...rest});
    }
    const clear = (x0, y0, x1, y1) => keep.push([x0, y0, x1, y1]);

    for (const [x, y, w, h] of L.cliffs || []) {
      add('cliff', x, y, [w, h, L.cone ? L.cone[0] - x : -999], {floor: true, seed: 77});
      fill(x, y, x + w, y + h - 6, ROCK);
      clear(x - 4, y, x + w, y + h + 4);
    }
    if (L.cone) add('cone', ...L.cone, [], {floor: true});
    if (L.falls) add('falls', L.falls[0], L.falls[1], [L.falls[2]], {moves: 4});
    for (const [x0, x1, y, h, gaps] of L.ledges || []) {
      add('ledge', x0, y, [x1 - x0, h, gaps.map(([x, w]) => [x - x0, w])], {floor: true});
      fill(x0, y + 2, x1 - 1, y + h - 2, ROCK, [FREE]);
      for (const [x, w] of gaps) fill(x - w / 2 + 2, y - 8, x + w / 2 - 2, y + h + 8, FREE, [ROCK]);
      clear(x0, y - 6, x1, y + h + 6);
    }
    if (L.mine) {
      add('mine', L.mine[0], L.mine[1], []);
      clear(L.mine[0] - 30, L.mine[1], L.mine[0] + 30, L.mine[1] + 40);
    }
    // Crossings reopen the water beneath them.
    const crossing = new Uint8Array(COLS * ROWS);
    function open(x0, y0, x1, y1, half) {
      const n = Math.ceil(Math.hypot(x1 - x0, y1 - y0) / 3), flat = Math.abs(x1 - x0) >= Math.abs(y1 - y0);
      for (let i = 0; i <= n; i++) {
        const x = x0 + (x1 - x0) * i / n, y = y0 + (y1 - y0) * i / n;
        for (let t = -half; t <= half; t += 4) {
          const c = Math.floor((x + (flat ? 0 : t)) / CELL), r = Math.floor((y + (flat ? t : 0)) / CELL);
          if (c < 0 || r < 0 || c >= COLS || r >= ROWS) continue;
          if (grid[r * COLS + c] !== WALL) grid[r * COLS + c] = FREE;
          crossing[r * COLS + c] = 1;
        }
      }
      clear(Math.min(x0, x1) - half - 4, Math.min(y0, y1) - half - 6, Math.max(x0, x1) + half + 4, Math.max(y0, y1) + half + 14);
    }
    for (const [x, y, w] of L.bridges) {
      add('bridge', x, y, [w, era], {floor: true});
      add('parapet', x, y + 13, [w, era]);
      open(x - w - 8, y, x + w + 8, y, 7);
    }
    for (const [i, [x0, y0, x1, y1, half]] of (L.decks || []).entries()) {
      if (!capital && biome !== 'Coast' && i >= Math.max(1, tier)) continue;
      add('deck', x0, y0, [x1 - x0, y1 - y0, half, era >= 3 && biome === 'Coast'], {floor: true});
      open(x0, y0, x1, y1, half - 5);
    }

    // Civic buildings and landmarks.
    const [hx, hy] = L.hall;
    const hall = tier < 3 ? 'cottageHall' : ['hall', 'temple', 'keep', 'keep', 'cityHall', 'cityHall', 'cityHall'][era];
    add(hall, hx, hy, [tier], {foot: [tier < 3 ? 34 : 54, 20], scale: ['temple', 'keep', 'cityHall'].includes(hall) ? 1.45 : 1});
    if (tier >= 3) add('fountain', ...L.fountain, [], {foot: [22, 12], moves: 4});
    if (L.windmill && (tier >= 3 || biome === 'Plains')) {
      if (has('clean', 5)) add('turbine', ...L.windmill, [58], {foot: [6, 5], moves: 12});
      else add('windmill', ...L.windmill, [], {foot: [21, 14], moves: 12});
    }
    if (L.mill && has('mill', 2)) add('watermill', ...L.mill, [], {foot: [28, 14], moves: 6});

    // Homes grow with a town. Later eras replace some of them.
    const gardens = [], homes = L.lots.length, count = capital ? homes : Math.min(homes, [0, 4, 7, 11, 15, 19, 23][tier]);
    for (const [i, [x, y, size, roof, chimney, mirror, use]] of L.lots.slice(0, count).entries()) {
      const half = Math.round(homeWidth(size) / 2);
      if (era >= 6 && L.pad && Math.hypot(x - L.pad[0], y - L.pad[1]) < 90) continue;
      if (era >= 3 && use === 'f') add('factory', x, y, [i % 2 ? 34 : 45], {foot: [32, 16], scale: 1.4});
      else if (era >= 3 && use !== 'n' && (use || i % 3)) {
        const glass = era >= 5 && use === 't';
        const floors = glass ? 5 + (i * 5) % 5 : era >= 4 && use ? 4 + i % 3 : 2 + i % 2;
        add('block', x, y, [size === 'l' ? 32 : 27, floors, glass, i], {foot: [24, 14], scale: 1.4});
      } else {
        add('house', x, y, [...SIZE[size], roof, !!chimney, i], {foot: [half, 15], flip: !!mirror, seed: i + 11});
        gardens.push([x + (mirror ? -1 : 1) * (half + 22), y + 2, i], [x + (mirror ? 14 : -14), y + 20, i]);
      }
    }
    if (capital && level > 1) for (const [x, y] of [[82,492],[288,82],[1090,330],[186,408],[700,560]].slice(0, level - 1))
      add('house', x, y, [...SIZE.s, 'blue', true, 60 + x], {foot: [18, 13], seed: x});

    // Public works and shared stores show their recorded progress.
    const works = {Irrigation: L.irrigation, 'Tree nursery': L.nursery, Stoneworks: L.stoneworks, Granary: L.granary,
      Bathhouse: L.bathhouse, Breakwater: capital ? L.lighthouse : null};
    const painter = {Irrigation: 'irrigation', 'Tree nursery': 'nursery', Stoneworks: 'stoneworks', Granary: 'granary',
      Bathhouse: 'bathhouse', Breakwater: 'lighthouse'};
    const feet = {Irrigation: null, 'Tree nursery': [34, 22], Stoneworks: [30, 18], Granary: [19, 14], Bathhouse: [32, 18], Breakwater: [40, 10]};
    const stores = {food: fifth(world.food ?? 0, world.pantry_capacity ?? 600), wood: fifth(world.wood ?? 0, 1000), stone: fifth(world.stone ?? 0, 1000)};
    const progress = [];
    for (const [name, spot] of Object.entries(works)) {
      if (!spot) continue;
      const work = world.projects?.[name], shared = !capital;
      const size = shared ? 0 : work?.level >= 6 ? 3 : work?.level >= 3 ? 2 : work?.level > 0 || name === 'Irrigation' && has('canals', 1) ? 1 : 0;
      if (size) add(painter[name], ...spot, [size, stores.food], {foot: feet[name], ...(name === 'Irrigation' && {moves: 6})});
      else if (!shared && work?.progress > 0) add('site', ...spot, [fifth(work.progress, work.goal)], {foot: [20, 12]});
      progress.push(size, !size && work?.progress > 0 ? fifth(work.progress, work.goal) : 0);
    }
    if (biome === 'Coast') add('lighthouse', ...L.lighthouse, [1, 0], {foot: [14, 10]});
    L.timber.forEach(([x, y], i) => { if (stores.wood > i * 5 / L.timber.length) add('timber', x, y, [Math.min(4, Math.max(1, stores.wood - i))], {foot: [16, 8]}); });
    L.stone.forEach(([x, y], i) => { if (stores.stone > i * 5 / L.stone.length) add('stones', x, y, [Math.min(4, Math.max(1, stores.stone - i))], {foot: [14, 8]}); });

    for (const [i, [x, y, color, shade]] of L.stalls.entries())
      if (capital || i < tier) add('stall', x, y, [color, shade, i], {foot: [20, 10]});
    if (L.pavilion && tier >= 2) add('pavilion', ...L.pavilion);
    for (const [x, y] of L.huts || []) add('hut', x, y, [], {foot: [11, 9]});
    for (const [x, y] of L.holes || []) {
      add('hole', x, y, [], {floor: true});
      fill(x - 3, y - 3, x + 3, y + 3, WATER);
    }
    for (const [i, [x, y, r]] of L.boats.entries())
      if ((tier >= 2 || i < 2) && !(i === 0 && L.ship && (era >= 5 || has('steam', 3)))) add('boat', x, y, [r, i], {moves: 2, bob: i});
    if (L.ship && (era >= 5 || has('steam', 3))) add('steamship', ...L.ship, [era], {moves: 2, scale: 1.25});
    for (const [stage, k, x, y, a, scale] of L.extra) if (era >= stage)
      add(k, x, y, a, {scale: k === 'turbine' ? 1 : scale || 1.3, foot: k === 'arches' ? null : [k === 'rampart' ? 0 : 9, 6], ...(k === 'turbine' && {moves: 12})});
    const train = !world.community || world.community.freight.some(s => s.mode === 'train' && (s.origin === town || s.dest === town));
    if (has('rail', 3) && L.rail) {
      add('tracks', L.rail[0], L.rail[2], [L.rail[1] - L.rail[0]], {floor: true});
      if (train) add('train', L.rail[0], L.rail[2] + 8, [era, has('steam', 3)], {moves: 2, scale: 1.15, run: L.rail[1] - L.rail[0]});
    }
    if (has('grid', 4)) for (const line of L.poles) add('powerGrid', line[0], line[1], [line.map((n, i) => n - line[i % 2])]);
    if (era >= 4 && L.cars) for (const path of L.cars) for (let i = 0; i < 4; i++)
      add('car', path[1], path[2], [['#e64332', '#45aade', '#ee9642', '#e1edf1'][i]], {moves: 1, scale: 1.3, drive: path, turn: i});
    if (has('clean', 5)) for (const [x, y] of L.solar) add('solar', x, y, [], {scale: 1.3});
    if (era >= 6 && L.pad) add('spaceport', ...L.pad, [world.civ?.pads || 0, world.civ?.flights || 0], {foot: [48, 26], scale: 1.2});
    for (const [x, y] of L.wells) add('well', x, y, [], {foot: [10, 7]});
    L.lines.forEach(([x, y, w], i) => { if (era < 5 && (capital || i < tier)) add('laundry', x, y, [w, i], {moves: 3}); });
    L.sheep.forEach(([x, y], i) => { if (era < 5) add('sheep', x, y, [i], {moves: 4, turn: i}); });
    L.hens.forEach(([x, y], i) => { if (era < 4) add('hens', x, y, [i], {moves: 4, turn: i}); });
    const civ = world.civ || {};
    const soil = Math.floor(Math.min(4, (civ.soil ?? 100) / 20)), haze = Math.ceil(Math.min(100, civ.pollution ?? 0) / 20);
    for (const [i, [x, y, w, h, golden]] of L.fields.entries()) {
      if (!capital && biome !== 'Plains' && i >= Math.max(1, tier - 1)) continue;
      add('field', x, y, [w, h, !!golden, soil], {floor: true, seed: i + 5});
      clear(x - 4, y - 4, x + w + 4, y + h + 6);
    }
    const [mx, my] = L.memorial;
    clear(mx - 62, my - 40, mx + 62, my + 58); // Trees in front would hide the stones.
    const graves = (world.graves || 0);
    if (graves) add('memorial', mx, my, [Math.min(60, graves)], {floor: true});
    yield;

    const orchard = L.orchard, fruit = fifth(world.stocks?.Orchards ?? 420, 420);
    for (let j = 0; j < orchard[3]; j++) for (let i = 0; i < orchard[2]; i++) {
      const x = orchard[0] + i * orchard[4] + j * 5 % 9, y = orchard[1] + j * orchard[5];
      if (water[at(x, y)] > -10 || keep.some(k => x > k[0] && x < k[2] && y > k[1] && y < k[3] + 6)) continue;
      fill(x, y - 2, x, y - 2, FRUIT, [FREE]);
      props.push({k: 'fruitTree', x, y, a: [(i + j) % 3, fruit], sway: 1});
    }
    clear(orchard[0] - 14, orchard[1] - 30, orchard[0] + orchard[2] * orchard[4], orchard[1] + orchard[3] * orchard[5]);
    const crowd = [];
    const spare = (x, y, gap) => {
      const i = at(x, y);
      if (water[i] > -9 || road[i] > -7 || ice?.[i] > -12 || lava?.[i] > -12) return false;
      if (keep.some(k => x > k[0] && x < k[2] && y > k[1] && y < k[3])) return false;
      return !crowd.some(t => Math.abs(t[0] - x) < gap && Math.abs(t[1] - y) < gap * .6);
    };
    // Trees stay clear of the ground in front of a building, or they would hide it.
    const roomy = (x, y, gap) => spare(x, y, gap) && !doors.some(d => x > d[0] && x < d[1] && y > d[2] && y < d[3]);
    const wild = {Forest: 1.15, Volcano: .8, Coast: .9, Plains: .8}[biome] || 1;
    for (const [x, y, w, h, n] of L.forests) {
      for (let i = 0; i < n * 2.6 * wild; i++) {
        const u = int(x, x + w), v = int(y, y + h);
        if (!roomy(u, v, 9)) continue;
        crowd.push([u, v]);
        const pine = rand() < (biome === 'Forest' ? .9 : biome === 'Snow' ? .8 : (x + y) % 5 > 2 ? .8 : .35);
        fill(u, v - 2, u, v - 2, TREE, [FREE]);
        props.push({k: biome === 'Coast' ? 'palm' : biome === 'Volcano' && rand() < .75 ? 'deadTree' : pine ? 'pine' : 'tree', x: u, y: v, a: [int(0, 5)], sway: 1});
      }
    }
    yield;
    // Kitchen gardens go wherever there is room beside a home.
    const planted = new Set();
    for (const [x, y, i] of gardens) {
      if (planted.has(i) || i % 4 === 3 || biome === 'Volcano') continue;
      if (![-17, 0, 17].every(d => spare(x + d, y - 6, 18) && spare(x + d, y + 8, 14))) continue;
      planted.add(i);
      props.push({k: 'patch', x, y, a: [i % 3], floor: true});
      clear(x - 20, y - 12, x + 20, y + 14);
    }
    // Loose trees, rocks, shrubs and flowers fill the open ground.
    for (let i = 0; i < 1500; i++) {
      const u = int(6, W - 6), v = int(14, H - 4), kind = rand();
      if (!(kind < .24 ? roomy(u, v, 21) : spare(u, v, 13))) continue;
      crowd.push([u, v]);
      if (kind < .24) {
        fill(u, v - 2, u, v - 2, TREE, [FREE]);
        props.push({k: biome === 'Coast' ? 'palm' : biome === 'Volcano' ? 'deadTree' : rand() < .3 ? 'pine' : 'tree', x: u, y: v, a: [int(0, 5)], sway: 1});
      } else if (kind < .36) props.push({k: 'bush', x: u, y: v, a: [int(0, 3)]});
      else if (kind < .43 || biome === 'Volcano' || biome === 'Mountains' && kind < .75) props.push({k: 'rock', x: u, y: v, a: [int(0, 5)]});
      else props.push({k: kind < .74 ? 'tallGrass' : 'flowers', x: u, y: v, a: [int(0, kind < .74 ? 3 : 7)], floor: true});
    }
    // Reeds and stones along the banks.
    for (let i = 0; i < 900; i++) {
      const u = int(3, W - 3), v = int(6, H - 3), d = water[at(u, v)];
      if (d < -6 || d > 1 || keep.some(k => u > k[0] && u < k[2] && v > k[1] && v < k[3])) continue;
      props.push({k: rand() < .55 ? 'rock' : 'reeds', x: u, y: v, a: [int(0, 2)], small: true});
    }
    props.sort((a, b) => a.y - b.y);

    // Only ground connected to the Commons counts as somewhere to stand.
    const reach = new Uint8Array(COLS * ROWS);
    const [cx, cy] = L.places.Commons, queue = [Math.floor(cy / CELL) * COLS + Math.floor(cx / CELL)];
    for (let r = -3; r < 4 && grid[queue[0]]; r++) queue[0] = Math.floor(cy / CELL + r) * COLS + Math.floor(cx / CELL);
    reach[queue[0]] = 1;
    for (let q = 0; q < queue.length; q++) {
      const c = queue[q] % COLS;
      for (const n of [queue[q] - COLS, queue[q] + COLS, c ? queue[q] - 1 : -1, c < COLS - 1 ? queue[q] + 1 : -1])
        if (n >= 0 && n < grid.length && !grid[n] && !reach[n]) { reach[n] = 1; queue.push(n); }
    }
    const cellAt = (x, y) => Math.max(0, Math.min(ROWS - 1, Math.floor(y / CELL))) * COLS + Math.max(0, Math.min(COLS - 1, Math.floor(x / CELL)));
    const blocked = (x, y) => !!grid[cellAt(x, y)];

    const cache = new Map();
    const NEXT_TO = {harvest: FRUIT, fish: WATER, log: TREE, mine: ROCK};
    function spots(place, kind, n) {
      const key = place + '/' + kind;
      let list = cache.get(key);
      if (!list) {
        const [px, py, rx, ry] = L.places[place], found = [], type = NEXT_TO[kind];
        const pool = queue.map(i => {
          const x = i % COLS * CELL + 4, y = Math.floor(i / COLS) * CELL + 4;
          return [x, y, Math.hypot((x - px) / rx, (y - py) / ry), i];
        }).sort((a, b) => a[2] - b[2]);
        const spread = (candidates, gapX, gapY) => {
          for (const [x, y, , i, face = 1] of candidates) {
            if (found.length >= 130) break;
            // Uneven spacing inside a cell keeps a crowd from looking like a grid.
            const u = x + (i * 37 % 7) - 3, v = y + (i * 53 % 7) - 3;
            if (!found.some(f => Math.abs(f[0] - u) < gapX && Math.abs(f[1] - v) < gapY)) found.push([u, v, face]);
          }
        };
        if (type) {
          const beside = [];
          for (const p of pool) {
            if (p[2] > 6) break;
            const c = p[3] % COLS, r = Math.floor(p[3] / COLS);
            for (const [dc, dr] of [[1, 0], [-1, 0], [1, -1], [-1, -1], [0, -1], [0, 1]]) {
              const a = c + dc, b = r + dr;
              if (a < 0 || b < 0 || a >= COLS || b >= ROWS || grid[b * COLS + a] !== type) continue;
              beside.push([...p, dc || (p[0] < px ? 1 : -1)]);
              break;
            }
          }
          spread(beside, 15, 9);
        }
        if (kind === 'build') spread(pool.filter(p => p[2] > .7), 16, 10);
        spread(pool, 15, 11);
        if (found.length < 110) spread(pool, 8, 7);
        cache.set(key, list = found);
      }
      return list.slice(0, n);
    }

    // A* over open ground. Roads and bridges are the easy way.
    function route(from, to) {
      const a = cellAt(...from), b = cellAt(...to);
      if (!reach[a] || !reach[b]) return null;
      const bx = b % COLS, by = Math.floor(b / COLS), cost = new Float32Array(COLS * ROWS).fill(Infinity), back = new Int32Array(COLS * ROWS).fill(-1);
      const heap = [[0, a]];
      cost[a] = 0;
      while (heap.length) {
        const top = heap[0], last = heap.pop();
        if (heap.length) {
          let i = 0;
          for (;;) {
            let k = i * 2 + 1;
            if (k >= heap.length) break;
            if (k + 1 < heap.length && heap[k + 1][0] < heap[k][0]) k++;
            if (heap[k][0] >= last[0]) break;
            heap[i] = heap[k]; i = k;
          }
          heap[i] = last;
        }
        const here = top[1];
        if (here === b) break;
        const c = here % COLS, r = Math.floor(here / COLS);
        for (let dr = -1; dr <= 1; dr++) for (let dc = -1; dc <= 1; dc++) {
          const u = c + dc, v = r + dr, n = v * COLS + u;
          if (!dc && !dr || u < 0 || v < 0 || u >= COLS || v >= ROWS || grid[n]) continue;
          if (dc && dr && (grid[r * COLS + u] || grid[v * COLS + c])) continue;
          const step = (dc && dr ? 1.414 : 1) * (crossing[n] || road[at(u * CELL + 4, v * CELL + 4)] > 0 ? 1 : 1.9);
          const total = cost[here] + step;
          if (total >= cost[n]) continue;
          cost[n] = total; back[n] = here;
          const item = [total + Math.hypot(u - bx, v - by), n];
          let i = heap.push(item) - 1;
          while (i && heap[(i - 1) >> 1][0] > item[0]) { heap[i] = heap[(i - 1) >> 1]; i = (i - 1) >> 1; }
          heap[i] = item;
        }
      }
      if (cost[b] === Infinity) return null;
      const cells = [];
      for (let n = b; n !== -1; n = back[n]) cells.push(n);
      cells.reverse();
      const path = [from[0], from[1]];
      for (let i = 1; i < cells.length - 1; i++)
        if (cells[i] - cells[i - 1] !== cells[i + 1] - cells[i]) path.push(cells[i] % COLS * CELL + 4, Math.floor(cells[i] / COLS) * CELL + 4);
      if (cells.length > 1) path.push(bx * CELL + 4, by * CELL + 4);
      path.push(to[0], to[1]);
      return path;
    }
    return {
      w: W, h: H, biome, era, tier, level, capital, layout: L, places: L.places, props, water, road, lava, ice, soil, haze, stores,
      winter: biome === 'Snow' || (world.season || '').toLowerCase() === 'winter' && biome !== 'Volcano' && biome !== 'Coast',
      season: (world.season || 'spring').toLowerCase(), blocked, spots, route,
      key: JSON.stringify([train, town, biome, level, era, world.season, Object.keys(known || {}).sort(), !!known, progress, stores, fruit, soil,
        graves, era >= 6 ? [civ.pads, civ.flights] : 0]),
    };
  };
  globalThis.Layouts = Layouts;
})();
