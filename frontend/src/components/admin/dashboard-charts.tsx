"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { formatINR } from "@/lib/format";

const CHANNEL_COLORS = ["#203D32", "#A87950", "#142B23", "#6B7280"];

export function AdminDashboardCharts({
  salesTrend,
  channelBreakdown,
}: {
  salesTrend: { date: string; value: number; orders: number }[];
  channelBreakdown: { channel: string; count: number }[];
}) {
  return (
    <div className="grid gap-6 lg:grid-cols-12">
      <Card className="lg:col-span-7">
        <CardHeader>
          <CardTitle>Order Value Trend (INR)</CardTitle>
        </CardHeader>
        <CardContent>
          {salesTrend.length === 0 ? (
            <div className="flex h-64 items-center justify-center text-sm text-charcoal/60">
              No sales orders in the selected date window.
            </div>
          ) : (
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={salesTrend} margin={{ top: 10, right: 12, left: 0, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E8DFD1" />
                  <XAxis dataKey="date" tick={{ fontSize: 11, fill: "#292929" }} />
                  <YAxis tick={{ fontSize: 11, fill: "#292929" }} />
                  <Tooltip
                    formatter={(val) => [formatINR(Number(val ?? 0)), "Order Value"]}
                  />
                  <Bar dataKey="value" fill="#203D32" radius={[4, 4, 0, 0]} isAnimationActive={false} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </CardContent>
      </Card>

      <Card className="lg:col-span-5">
        <CardHeader>
          <CardTitle>Orders by Channel</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={channelBreakdown}
                layout="vertical"
                margin={{ top: 10, right: 20, left: 20, bottom: 0 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#E8DFD1" />
                <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11 }} />
                <YAxis
                  dataKey="channel"
                  type="category"
                  width={110}
                  tick={{ fontSize: 11, fill: "#292929" }}
                />
                <Tooltip />
                <Bar dataKey="count" radius={[0, 4, 4, 0]} isAnimationActive={false}>
                  {channelBreakdown.map((entry, index) => (
                    <Cell key={entry.channel} fill={CHANNEL_COLORS[index % CHANNEL_COLORS.length]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
