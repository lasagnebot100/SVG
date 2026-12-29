// Kleiner JSON-Leser und -Schreiber: Unitys JsonUtility kann keine Listen mit gemischten Werten.
// Objekte werden Dictionary<string, object>, Listen List<object>, Zahlen double.
using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.Text;

namespace PlotartLink
{
    public static class Json
    {
        public static object Read(string text)
        {
            int i = 0;
            return Value(text, ref i);
        }

        static void Skip(string s, ref int i) { while (i < s.Length && s[i] <= ' ') i++; }

        static object Value(string s, ref int i)
        {
            Skip(s, ref i);
            switch (s[i])
            {
                case '{':
                    {
                        var d = new Dictionary<string, object>();
                        i++; Skip(s, ref i);
                        if (s[i] == '}') { i++; return d; }
                        while (true)
                        {
                            Skip(s, ref i);
                            string key = Text(s, ref i);
                            Skip(s, ref i); i++;                        // :
                            d[key] = Value(s, ref i);
                            Skip(s, ref i);
                            if (s[i++] == '}') return d;
                        }
                    }
                case '[':
                    {
                        var l = new List<object>();
                        i++; Skip(s, ref i);
                        if (s[i] == ']') { i++; return l; }
                        while (true)
                        {
                            l.Add(Value(s, ref i));
                            Skip(s, ref i);
                            if (s[i++] == ']') return l;
                        }
                    }
                case '"': return Text(s, ref i);
                case 't': i += 4; return true;
                case 'f': i += 5; return false;
                case 'n': i += 4; return null;
            }
            int start = i;
            while (i < s.Length && "+-.eE0123456789".IndexOf(s[i]) >= 0) i++;
            if (i == start) throw new FormatException("JSON, Stelle " + i);
            return double.Parse(s.Substring(start, i - start), CultureInfo.InvariantCulture);
        }

        static string Text(string s, ref int i)
        {
            var b = new StringBuilder();
            i++;
            while (s[i] != '"')
            {
                char c = s[i++];
                if (c == '\\')
                {
                    c = s[i++];
                    switch (c)
                    {
                        case 'n': c = '\n'; break;
                        case 't': c = '\t'; break;
                        case 'r': c = '\r'; break;
                        case 'b': c = '\b'; break;
                        case 'f': c = '\f'; break;
                        case 'u': c = (char)Convert.ToInt32(s.Substring(i, 4), 16); i += 4; break;
                    }
                }
                b.Append(c);
            }
            i++;
            return b.ToString();
        }

        public static string Write(object o)
        {
            switch (o)
            {
                case null: return "null";
                case bool b: return b ? "true" : "false";
                case string s:
                    {
                        var t = new StringBuilder("\"");
                        foreach (char c in s)
                            if (c == '"' || c == '\\') t.Append('\\').Append(c);
                            else if (c < ' ') t.Append("\\u").Append(((int)c).ToString("x4"));
                            else t.Append(c);
                        return t.Append('"').ToString();
                    }
                case IDictionary d:
                    {
                        var parts = new List<string>();
                        foreach (DictionaryEntry e in d) parts.Add(Write(e.Key.ToString()) + ":" + Write(e.Value));
                        return "{" + string.Join(",", parts) + "}";
                    }
                case IEnumerable l:
                    {
                        var parts = new List<string>();
                        foreach (object x in l) parts.Add(Write(x));
                        return "[" + string.Join(",", parts) + "]";
                    }
                default: return Convert.ToString(o, CultureInfo.InvariantCulture);
            }
        }
    }
}
