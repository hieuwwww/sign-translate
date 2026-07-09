using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Data;
using System.Drawing;
using System.Text;
using System.Windows.Forms;

namespace TuDien
{
    public partial class frmAdd : Form
    {
        public frmAdd()
        {
            InitializeComponent();
        }
        public string dic, syn, form;
        public DialogResult ADD_SYN()
        {
            this.Text = "Add new words to Synonym";
            textBox1.Text = dic;
            textBox2.Text = syn;
            textBox3.Text = form;
            return this.ShowDialog();
        }

        bool is_Dic = false;
        public DialogResult ADD_DIC()
        {
            is_Dic = true;
            this.Text = "Add new words to Dictionary";
            this.Height = 221;
            textBox1.Text = dic;
            textBox2.Hide();
            label2.Hide();
            textBox3.Text = form;
            button1.Text = "Add Dictionary";
            return this.ShowDialog();
        }

        private void button1_Click(object sender, EventArgs e)
        {
            //textBox1 && textBox2 readonly
            form = textBox3.Text;
        }

        private void frmAdd_Shown(object sender, EventArgs e)
        {
            if (is_Dic)
                this.Height = 221;
        }

        private void frmAdd_Load(object sender, EventArgs e)
        {
            if (is_Dic)
                this.Height = 221;
        }
    }
}
