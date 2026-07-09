using System;
using System.Collections.Generic;
using System.Data;
using System.Data.OleDb;
using System.Text;

namespace LibOleDB
{
    public class OleDB
    {
        private string ConnectionString;                    //lưu thông tin chuỗi kết nối

        /// <summary>
        /// hàm tạo
        /// </summary>
        /// <param name="ConnectionString">Thông tin chuỗi kết nối</param>
        public OleDB(string ConnectionString)               
        {
            this.ConnectionString = ConnectionString;
        }

        /// <summary>
        /// hàm thực thi sql đặt trong OleDbCommand
        /// </summary>
        /// <param name="cm">đây là đối tượng chứa sql hoặc sp_</param>
        /// <returns>trả về bảng dữ liệu</returns>
        public DataTable Query(OleDbCommand cm)
        {
            using (OleDbConnection cn = new OleDbConnection(ConnectionString))
            {
                cn.Open();
                cm.Connection = cn;
                OleDbDataReader dr = cm.ExecuteReader();//thực thi SQL -> trả về dr
                DataTable dt = new DataTable();// tạo 1 bảng trống để lưu dữ liệu đọc được
                dt.Load(dr);    //Lấy hết dữ liệu trong dr vào dt
                return dt;  //trả về kq
            }
        }
        /// <summary>
        /// thực thi câu lệnh sql
        /// </summary>
        /// <param name="sql">SQL dạng select</param>
        /// <returns>Trả về bảng dữ liệu</returns>
        public DataTable Query(string sql)
        {
            using (OleDbCommand cm = new OleDbCommand(sql))
            {
                return Query(cm);
            }
        }
        /// <summary>
        /// thực thi 1 sql không trả về dữ liệu
        /// </summary>
        /// <param name="cm">OleDbCommand</param>
        /// <returns>Trả về số lượng bản ghi bị tác động</returns>
        public int RunSQL(OleDbCommand cm)
        {
            using (OleDbConnection cn = new OleDbConnection(ConnectionString))
            {
                cn.Open();
                cm.Connection = cn;
                return cm.ExecuteNonQuery();//thực thi SQL -> trả về số dòng bị tác động
            }
        }
        /// <summary>
        /// thực thi 1 sql loại không trả về dữ liệu
        /// </summary>
        /// <param name="sql">SQL trực tiếp, không chứa tham số</param>
        /// <returns>Trả về số lượng bản ghi bị tác động</returns>
        public int RunSQL(string sql)
        {
            using (OleDbCommand cm = new OleDbCommand(sql))
            {
                return RunSQL(cm);
            }
        }

        /// <summary>
        /// thực thi cm
        /// </summary>
        /// <param name="cm">cm chứa sql hoặc sp_, có thể có tham số</param>
        /// <returns>Trả về giá trị trong dòng 1 cột 1</returns>
        public object Scalar(OleDbCommand cm)
        {
            using (OleDbConnection cn = new OleDbConnection(ConnectionString))
            {
                cn.Open();
                cm.Connection = cn;
                return cm.ExecuteScalar();
            }
        }
        /// <summary>
        /// thực thi SQL
        /// </summary>
        /// <param name="sql">SQL trực tiếp, không chứa tham số</param>
        /// <returns>Trả về giá trị trong dòng 1 cột 1</returns>
        public object Scalar(string sql)
        {
            using (OleDbCommand cm = new OleDbCommand(sql))
            {
                return Scalar(cm);
            }
            
        }
    }
}
