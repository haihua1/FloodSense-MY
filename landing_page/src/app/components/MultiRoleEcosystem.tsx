import { Users, Building2, LineChart } from "lucide-react";

export function MultiRoleEcosystem() {
  const roles = [
    {
      role: "Citizen",
      icon: Users,
      benefit: "Receives early warnings to move vehicles and secure property.",
      color: "bg-blue-500",
      bgColor: "bg-blue-500/20",
      borderColor: "border-blue-500/30"
    },
    {
      role: "City Admin",
      icon: Building2,
      benefit: "Monitors drainage capacity and deploys emergency pumps ahead of time.",
      color: "bg-[#F39C12]",
      bgColor: "bg-orange-500/20",
      borderColor: "border-orange-500/30"
    },
    {
      role: "Data Scientist",
      icon: LineChart,
      benefit: "Accesses model performance metrics (MAE/RMSE) and historical CSV exports.",
      color: "bg-purple-500",
      bgColor: "bg-purple-500/20",
      borderColor: "border-purple-500/30"
    }
  ];

  return (
    <section id="ecosystem" className="py-20 bg-gray-900">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="text-center mb-16">
          <h2 className="font-['Montserrat'] font-bold text-4xl text-white mb-4">
            Multi-Role Ecosystem
          </h2>
          <p className="font-['Inter'] text-lg text-gray-400 max-w-2xl mx-auto">
            Designed to serve every stakeholder in flood prevention and response
          </p>
        </div>

        <div className="grid md:grid-cols-3 gap-8">
          {roles.map((item, index) => {
            const Icon = item.icon;
            return (
              <div
                key={index}
                className={`${item.bgColor} backdrop-blur-sm rounded-2xl p-8 border ${item.borderColor} hover:shadow-lg hover:shadow-blue-500/10 transition-all`}
              >
                <div className={`w-16 h-16 ${item.color} rounded-xl flex items-center justify-center mb-6 shadow-lg`}>
                  <Icon className="w-8 h-8 text-white" />
                </div>

                <h3 className="font-['Montserrat'] font-bold text-2xl text-white mb-4">
                  {item.role}
                </h3>

                <p className="font-['Inter'] text-gray-300 leading-relaxed">
                  {item.benefit}
                </p>
              </div>
            );
          })}
        </div>

        {/* Ecosystem Table */}
        <div className="mt-16 bg-gray-800/50 backdrop-blur-sm rounded-2xl shadow-lg overflow-hidden border border-gray-700">
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="bg-gradient-to-r from-[#2E86AB] to-[#1A5276] text-white">
                <tr>
                  <th className="px-6 py-4 text-left font-['Montserrat'] font-bold">Role</th>
                  <th className="px-6 py-4 text-left font-['Montserrat'] font-bold">Benefit</th>
                </tr>
              </thead>
              <tbody className="font-['Inter']">
                {roles.map((item, index) => (
                  <tr
                    key={index}
                    className={`${index % 2 === 0 ? 'bg-gray-900/30' : 'bg-gray-800/30'} hover:bg-blue-500/10 transition-colors`}
                  >
                    <td className="px-6 py-4">
                      <div className="flex items-center gap-3">
                        <div className={`w-10 h-10 ${item.color} rounded-lg flex items-center justify-center flex-shrink-0 shadow-md`}>
                          <item.icon className="w-5 h-5 text-white" />
                        </div>
                        <span className="font-medium text-white">{item.role}</span>
                      </div>
                    </td>
                    <td className="px-6 py-4 text-gray-300">{item.benefit}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </section>
  );
}
