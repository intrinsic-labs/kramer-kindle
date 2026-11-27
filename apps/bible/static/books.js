/* The 66 books: code, name, short name for the grid, chapters. The same list
   as canon.py (a test keeps them alike). Facts, not text: the page needs
   them before the helper is up. */
var BOOKS = [
  ["GEN", "Genesis", "Gen", 50],
  ["EXO", "Exodus", "Exod", 40],
  ["LEV", "Leviticus", "Lev", 27],
  ["NUM", "Numbers", "Num", 36],
  ["DEU", "Deuteronomy", "Deut", 34],
  ["JOS", "Joshua", "Josh", 24],
  ["JDG", "Judges", "Judg", 21],
  ["RUT", "Ruth", "Ruth", 4],
  ["1SA", "1 Samuel", "1 Sam", 31],
  ["2SA", "2 Samuel", "2 Sam", 24],
  ["1KI", "1 Kings", "1 Kgs", 22],
  ["2KI", "2 Kings", "2 Kgs", 25],
  ["1CH", "1 Chronicles", "1 Chr", 29],
  ["2CH", "2 Chronicles", "2 Chr", 36],
  ["EZR", "Ezra", "Ezra", 10],
  ["NEH", "Nehemiah", "Neh", 13],
  ["EST", "Esther", "Esth", 10],
  ["JOB", "Job", "Job", 42],
  ["PSA", "Psalms", "Ps", 150],
  ["PRO", "Proverbs", "Prov", 31],
  ["ECC", "Ecclesiastes", "Eccl", 12],
  ["SNG", "Song of Solomon", "Song", 8],
  ["ISA", "Isaiah", "Isa", 66],
  ["JER", "Jeremiah", "Jer", 52],
  ["LAM", "Lamentations", "Lam", 5],
  ["EZK", "Ezekiel", "Ezek", 48],
  ["DAN", "Daniel", "Dan", 12],
  ["HOS", "Hosea", "Hos", 14],
  ["JOL", "Joel", "Joel", 3],
  ["AMO", "Amos", "Amos", 9],
  ["OBA", "Obadiah", "Obad", 1],
  ["JON", "Jonah", "Jonah", 4],
  ["MIC", "Micah", "Mic", 7],
  ["NAM", "Nahum", "Nah", 3],
  ["HAB", "Habakkuk", "Hab", 3],
  ["ZEP", "Zephaniah", "Zeph", 3],
  ["HAG", "Haggai", "Hag", 2],
  ["ZEC", "Zechariah", "Zech", 14],
  ["MAL", "Malachi", "Mal", 4],
  ["MAT", "Matthew", "Matt", 28],
  ["MRK", "Mark", "Mark", 16],
  ["LUK", "Luke", "Luke", 24],
  ["JHN", "John", "John", 21],
  ["ACT", "Acts", "Acts", 28],
  ["ROM", "Romans", "Rom", 16],
  ["1CO", "1 Corinthians", "1 Cor", 16],
  ["2CO", "2 Corinthians", "2 Cor", 13],
  ["GAL", "Galatians", "Gal", 6],
  ["EPH", "Ephesians", "Eph", 6],
  ["PHP", "Philippians", "Phil", 4],
  ["COL", "Colossians", "Col", 4],
  ["1TH", "1 Thessalonians", "1 Th", 5],
  ["2TH", "2 Thessalonians", "2 Th", 3],
  ["1TI", "1 Timothy", "1 Tim", 6],
  ["2TI", "2 Timothy", "2 Tim", 4],
  ["TIT", "Titus", "Titus", 3],
  ["PHM", "Philemon", "Phlm", 1],
  ["HEB", "Hebrews", "Heb", 13],
  ["JAS", "James", "Jas", 5],
  ["1PE", "1 Peter", "1 Pet", 5],
  ["2PE", "2 Peter", "2 Pet", 3],
  ["1JN", "1 John", "1 Jn", 5],
  ["2JN", "2 John", "2 Jn", 1],
  ["3JN", "3 John", "3 Jn", 1],
  ["JUD", "Jude", "Jude", 1],
  ["REV", "Revelation", "Rev", 22]
];
var Books = (function () {
  var at = {}, i;
  for (i = 0; i < BOOKS.length; i++) { at[BOOKS[i][0]] = i; }
  function index(code) { return at.hasOwnProperty(code) ? at[code] : -1; }
  function name(code) { var i = index(code); return i < 0 ? '' : BOOKS[i][1]; }
  function chapters(code) { var i = index(code); return i < 0 ? 0 : BOOKS[i][3]; }
  /* 'John 3', 'Psalm 23' */
  function title(code, c) { return (code === 'PSA' ? 'Psalm' : name(code)) + ' ' + c; }
  function short(code, c) { var i = index(code); return (i < 0 ? '' : BOOKS[i][2]) + ' ' + c; }
  /* the chapter `by` (1 or -1) away, across books: [code, chapter] or null past either end */
  function step(code, c, by) {
    var i = index(code);
    c += by;
    if (c < 1) { if (i <= 0) { return null; } i--; c = BOOKS[i][3]; }
    else if (c > BOOKS[i][3]) { if (i >= BOOKS.length - 1) { return null; } i++; c = 1; }
    return [BOOKS[i][0], c];
  }
  /* 'JHN.3.16' -> {b, c, v}, or null */
  function parse(ref) {
    var p = String(ref || '').split('.'), c = parseInt(p[1], 10), v = parseInt(p[2], 10);
    if (p.length !== 3 || index(p[0]) < 0 || !(c >= 1 && c <= chapters(p[0])) || !(v >= 1)) { return null; }
    return { b: p[0], c: c, v: v };
  }
  function ref(b, c, v) { return b + '.' + c + '.' + v; }
  return { index: index, name: name, chapters: chapters, title: title, short: short, step: step, parse: parse, ref: ref, OLD: 39 };
})();
