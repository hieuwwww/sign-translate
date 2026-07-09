using SyntaxTool;
using System;
using System.Collections.Generic;
using System.Text;

namespace TuDien
{
    public class myDic
    {
        public int Key;
        public string Value;
        public myDic() { }
        public myDic(int key, string value) { this.Key = key; this.Value = value; }

        public static void Add(List<myDic> L, int key, string value)
        {
            L.Add(new myDic(key, value));
        }
    }
    class TachNode
    {

        public static List<myDic> Dic;
        public static List<string> Ignore;

        public static List<string> Missing;
        public static List<string> MissingAdd = new List<string>();
        public static List<string> MissingRemove = new List<string>();

        int stt = 0;
        string kqText = "";
        string treeLabel = "";
        string lastLabel = "";

        public Sentence sentence = new Sentence();
        string duyetCay(Node node, List<string> LabelLoaiBo)
        {
            stt++;
            string s = "";

            if (node.childs != null) //node chứa các node con
            {
                if (node.LABEL == "") node.LABEL = node.name;
                lastLabel = node.name;
                // s += string.Format("{2} LABEL={1}\r\n", node.name, node.LABEL, stt);
                if (!LabelLoaiBo.Contains(node.name))
                {
                    treeLabel = node.LABEL;
                    foreach (Node x in node.childs)
                    {
                        x.LABEL = node.LABEL + "," + x.name;
                        s += duyetCay(x, LabelLoaiBo);
                    }
                }
                else
                {
                    bool loaibo = true;
                    if (node.name == "R")
                    {
                        string value = node.childs[0].name.ToLower();
                        if (node.childs != null && node.childs.Count == 1 && (value == "không" || value == "chưa"))
                        {
                            loaibo = false;
                            s += duyetCay(node.childs[0], LabelLoaiBo);
                        }
                    }
                    if (loaibo)
                    {
                        // s += "----> LOAI BO " + node.LABEL + "\r\n";
                    }
                }

            }
            else
            {
                kqText += node.name + " ";
                //s += string.Format("{1} TEXT={0}\r\nLASTLABEL={2}\r\n", node.name, stt, treeLabel);

                sentence.Add(new SentenceItem(lastLabel, node.name));
            }
            return s;
        }
        //================================================

        void tach_node(string str_input)
        {
            sentence.Clear();

            SyntaxChecker checker = new SyntaxChecker();
            Tree cay = checker.CreateTreeObjFromVTBBracketedStr(str_input);
            if (cay == null)
            {
                Console.WriteLine(str_input + "*Có lỗi cú pháp*");
            }
            else
            {
                string s = "";
                stt = 0;
                kqText = treeLabel = lastLabel = "";
                List<string> LabelLoaiBo = new List<string>();
                s = duyetCay(cay.root, LabelLoaiBo);
                //Console.WriteLine(s);
            }

        }

        public void xuly(string dau_vao, out string ds_thua, out string kq_thay_the, out string kq_rut_gon)
        {
            tach_node(dau_vao);
            ds_thua = "";
            kq_thay_the = "";
            kq_rut_gon = "";

            List<string> lst_move_last = new List<string> { "mấy", "không", "gì", "ai" };
            bool will_move_last = false;
            string will_move_last_str = "";

            foreach (SentenceItem word in sentence.Item)
            {
                bool foundInDIC = false;        //coi như ko thấy trong từ điển
                string kq = word.Text;  //coi như chưa thay đc từ nào trong từ điển

                if (word.Text != null)  //chỉ làm việc với từ khác rỗng
                {
                    if (Ignore.Contains(kq.ToLower())) continue; //từ này trong tập loại bỏ bỏ qua từ này, sang từ khác trong câu
                    string word_Text = word.Text.ToLower();
                    //từ không trong tập loại bỏ
                    //thì so sánh với từng từ trong tập từ điển
                    foreach (myDic itemDic in Dic)
                    {
                        if (itemDic.Value.Equals(word.Text, StringComparison.OrdinalIgnoreCase))
                        {
                            kq = string.Format("${0}", itemDic.Key);  //thay thế từ này bằng $ID trong từ điển
                            foundInDIC = true;  //đánh dấu đã thấy trong từ điển, (đã thay thế)
                            break;      //ko cần tìm ID khác trong từ điển, kết thúc làm việc với tập từ điển
                        }
                    }

                    if (!foundInDIC)    //nếu ko thấy trong từ điển
                    {
                        //nó là cái mà ko thay thế được, bổ xung vào tập missing

                        //ds_thua lầ chuỗi cập nhập lên cột cuối trên lưới
                        ds_thua += string.Format("[{0}] ", word.Text); //lấy text ko thay đc lên lưới


                        //cho vào tập. (ko lặp)
                        if (!Missing.Contains(word_Text))
                        {
                            Missing.Add(word_Text);           //add vào tập all missing
                            MissingAdd.Add(word_Text);     //add vào tập missing mới, tập này sẽ update vào csdl
                        }
                    }
                    kq_thay_the += kq + " ";

                    if (lst_move_last.Contains(word_Text))
                    {
                        will_move_last = true;
                        will_move_last_str = word_Text;
                    }
                    else
                    {
                        kq_rut_gon += word.Text + " ";
                    }
                }
            } //duyệt hết các word trong câu

            if (will_move_last)
            {
                kq_rut_gon += will_move_last_str;
            }

            List<char> dau_cau = new List<char> { '!', '?', '.' };
            foreach (char dau in dau_cau)
            {
                int a = kq_rut_gon.IndexOf(dau);
                if (a >= 0)
                {
                    //thấy, xóa nó, đặt vào cuối
                    kq_rut_gon = kq_rut_gon.Substring(0, a - 1) + kq_rut_gon.Substring(a + 1) + " " + dau;
                }
            }

            //bay gio la may gio => bay gio may gio => bay gio gio may
        }
    }
}
