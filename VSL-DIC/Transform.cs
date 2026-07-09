using System;
using System.Collections.Generic;
using System.Text;

namespace SyntaxTool
{
    #region Định nghĩa 1 node trong câu gồm nhãn và nội dung
    class SentenceItem
    {
        public string Label { get; private set; }
        public string Text { get; private set; }
        public SentenceItem(string Label, string Text)
        {
            this.Label = Label;
            this.Text = Text;
        }
        override
        public string ToString()
        {
            //return string.Format("[{0}:{1}]", Label, Text);
            return Text;
        }

        public bool sameLabel(RuleItem RI)
        {
            return Label == RI.Label;
        }
    }
    #endregion

    #region Định nghĩa 1 câu gồm nhiều node

    class Sentence
    {
        public List<SentenceItem> Item { get; private set; }
        public Sentence()
        {
            Item = new List<SentenceItem>();
        }
        public int Count { get { return Item.Count; } }
        public void Add(string Label, string Text)
        {
            Item.Add(new SentenceItem(Label, Text));
        }
        public void Add(SentenceItem N)
        {
            Item.Add(N);
        }
        public void Clear()
        {
            Item.Clear();
        }

        override
        public string ToString()
        {
            string s = "";
            foreach (SentenceItem N in Item)
            {
                s += string.Format("{0} ", N);
            }
            return s;
        }

        private bool MatchRule(int startIndex, Rule R)
        {
            for (int i = 0; i < R.Count; i++)
            {
                if (!this.Item[startIndex + i].sameLabel(R.Item[i]))
                    return false;
            }
            return true;
        }



        public Sentence Tranform(Rule R)
        {
            Sentence T = new Sentence();
            //tìm trong câu gốc đoạn nào trùng với các nhãn của luật R
            int ci = 0;
            while (ci < Item.Count)
            {
                if (MatchRule(ci, R))
                {
                    for (int i = 0; i < R.Count; i++)
                    {
                        T.Add(Item[ci + R.getOffset(i)]);
                    }
                    ci += R.Item.Count;
                }
                else
                {
                    T.Add(Item[ci]);
                    ci++;
                }
            }
            return T;
        }
    }
    #endregion

    #region Định nghĩa 1 phần tử luật gồm nhãn và thứ tự
    class RuleItem
    {
        public string Label { get; private set; }
        public int Order { get; private set; }
        public RuleItem(string Label, int Order)
        {
            this.Label = Label;
            this.Order = Order;
        }

        override
        public string ToString()
        {
            return string.Format("[{0},{1}] ", Label, Order);
        }
    }
    #endregion

    #region Định nghĩa 1 luật gồm nhiều phần tử luật
    class Rule
    {
        public List<RuleItem> Item { get; private set; }
        public Rule()
        {
            Item = new List<RuleItem>();
        }

        public int Count { get { return Item.Count; } }
        bool checkUniqueOrder(int Order)
        {
            foreach (RuleItem r in Item)
                if (r.Order == Order)
                    return false;
            return true;
        }

        public void Clear()
        {
            Item.Clear();
        }
        public RuleItem Add(string Label, int Order)
        {
            if (checkUniqueOrder(Order))
            {
                RuleItem r = new RuleItem(Label, Order);
                Item.Add(r);
                return r;
            }
            else
                return null;
        }


        public void AddRuleString(string s)
        {
            this.Clear();
            char[] sp1 = { '>' };
            string[] a = s.Split(sp1, StringSplitOptions.RemoveEmptyEntries);
            if (a.Length == 2)
            {
                char[] sp2 = { ' ', '\r', '\n', '\t', ',' };
                string[] s1 = a[0].Split(sp2, StringSplitOptions.RemoveEmptyEntries);
                string[] s2 = a[1].Split(sp2, StringSplitOptions.RemoveEmptyEntries);
                if (s1.Length == s2.Length)
                {
                    foreach (string Label in s1)
                    {
                        int Order = -1;
                        for (int i = 0; i < s2.Length; i++)
                        {
                            if (Label == s2[i])
                                Order = i;
                        }
                        if (Order >= 0)
                        {
                            this.Add(Label, Order);
                        }
                    }
                }
            }
        }
        override
        public string ToString()
        {
            string s = "";
            foreach (RuleItem r in Item)
            {
                s += r.ToString();
            }
            return s;
        }

        public int getOffset(int i)
        {
            int stt = 0;
            foreach (RuleItem r in Item)
            {
                if (r.Order == i) return stt;
                stt++;
            }
            return i;
        }

    }
    #endregion
    class Transform
    {
        private Sentence C;
        private Rule R;
        public Transform(Sentence C, Rule R)
        {
            this.C = C;
            this.R = R;
        }


        override
        public string ToString()
        {
            Sentence T = C.Tranform(R);
            return T.ToString();
        }


    }
}
